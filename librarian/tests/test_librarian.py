#!/usr/bin/env python3
"""Offline tests: the whole pipeline against a fake kiwix-serve and a fake Ollama.

Run: python3 -m unittest discover -s librarian/tests
"""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import librarian  # noqa: E402

BOOK = "medlineplus_test_2025-01"
PAGE = f"/content/{BOOK}/ency/article/000033.htm"
HTML = """<html><head><title>Bee sting</title><script>var x = 'ignore me';</script></head><body>
<nav>Home | Health Topics | Drugs</nav>
<main><h1>Insect bites and stings</h1>
<p>For a bee sting, scrape the stinger out with a fingernail or credit card. Do not squeeze it.</p>
<p>Wash the area with soap and water. Put ice wrapped in a cloth on the sting for 10 minutes to reduce swelling.</p>
<p>Call emergency services if the person has trouble breathing, swelling of the lips or throat, or fainting.</p>
<p>""" + "Some filler text about other insects and ticks. " * 40 + """</p></main>
<footer>Copyright</footer></body></html>"""
SEARCH = f"""<?xml version="1.0"?><rss xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/"><channel>
<opensearch:totalResults>1</opensearch:totalResults>
<item><title>Insect bites and stings</title><link>{PAGE}</link><description>bee sting</description></item>
</channel></rss>"""
EMPTY = """<?xml version="1.0"?><rss xmlns:opensearch="http://a9.com/-/spec/opensearch/1.1/"><channel>
<opensearch:totalResults>0</opensearch:totalResults></channel></rss>"""


class Fake(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == "/search":
            pattern = urllib.parse.parse_qs(u.query)["pattern"][0]
            body = SEARCH if ("sting" in pattern or "bee" in pattern or "treat" in pattern) else EMPTY
        elif u.path == PAGE:
            body = HTML
        else:
            self.send_response(404)
            self.end_headers()
            return
        self._ok(body.encode())

    def do_POST(self):  # Ollama /api/chat, or a /v1/rerank endpoint
        req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        if self.path == "/v1/rerank":  # scores the documents in reverse order
            n = len(req["documents"])
            return self._ok(json.dumps({"results": [{"index": i, "relevance_score": float(i)}
                                                    for i in range(n)]}).encode())
        prompt = req["messages"][-1]["content"]
        answer = "Scrape the stinger out and put ice on it [1]. See also [9]." if "stinger" in prompt else "NOT_IN_LIBRARY"
        self._ok(json.dumps({"message": {"role": "assistant", "content": answer}}).encode())

    def _ok(self, body):
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class TestLibrarian(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), Fake)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        cls.tmp = tempfile.mkdtemp()
        cat = os.path.join(cls.tmp, "catalog.json")
        with open(cat, "w") as f:
            json.dump({"books": [{"name": BOOK, "title": "MedlinePlus", "description": "health",
                                  "good_for": "first aid", "keywords": "sting bite", "fulltext_index": True}]}, f)
        cls.lib = librarian.Librarian(base, "http://box.local:8080", base, "fake", cat)

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()
        cls.srv.server_close()

    def test_html_to_text_skips_noise(self):
        title, text = librarian.html_to_text(HTML)
        self.assertEqual(title, "Bee sting")
        self.assertIn("scrape the stinger", text)
        self.assertNotIn("ignore me", text)
        self.assertNotIn("Health Topics", text)
        self.assertNotIn("Copyright", text)

    def test_chunk_and_bm25(self):
        chunks = librarian.chunk("word " * 500)
        self.assertTrue(all(len(c.split()) <= 180 for c in chunks))
        scores = librarian.bm25(["bee"], [["bee", "sting"], ["tick", "bite"]])
        self.assertGreater(scores[0], scores[1])

    def test_key_terms(self):
        self.assertEqual(librarian.key_terms("How do I treat a bee sting?"), ["treat", "bee", "sting"])

    def test_answer_cites_and_links(self):
        r = self.lib.ask("How do I treat a bee sting?")
        self.assertFalse(r["refused"])
        self.assertEqual([c["n"] for c in r["citations"]], [1])
        self.assertEqual(r["citations"][0]["url"], "http://box.local:8080" + PAGE)
        self.assertNotIn("[9]", r["answer"])  # made-up citation numbers are removed
        self.assertIn("Sources:", librarian.format_answer(r))

    def test_refuses_when_nothing_found(self):
        r = self.lib.ask("What is the airspeed of an unladen swallow?")
        self.assertTrue(r["refused"])
        self.assertEqual(r["answer"], librarian.REFUSAL)

    def test_library_down_is_not_a_refusal(self):
        lib = librarian.Librarian("http://127.0.0.1:9", None, self.lib.ollama, "fake",
                                  os.path.join(self.tmp, "catalog.json"))
        r = lib.ask("How do I treat a bee sting?")
        self.assertIn("error", r)
        self.assertEqual(r["answer"], librarian.LIBRARY_DOWN)

    def test_openai_endpoint(self):
        srv = ThreadingHTTPServer(("127.0.0.1", 0), librarian.make_handler(self.lib))
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            import urllib.request
            body = json.dumps({"model": "bugout-librarian", "messages": [
                {"role": "user", "content": "How do I treat a bee sting?"}]}).encode()
            req = urllib.request.Request(f"http://127.0.0.1:{srv.server_address[1]}/v1/chat/completions", body,
                                         {"Content-Type": "application/json"})
            out = json.loads(urllib.request.urlopen(req, timeout=10).read())
            self.assertIn("Sources:", out["choices"][0]["message"]["content"])
        finally:
            srv.shutdown()
            srv.server_close()

    def test_rerank_reorders_and_falls_back(self):
        lib = self.lib
        ps = [dict(p, score=1.0) for p in TestAccuracyOptions.PASSAGES]
        lib.rerank = lib.ollama  # the fake server also answers /v1/rerank
        try:
            self.assertEqual([p["title"] for p in lib.rerank_passages("q", list(ps))], ["Pit viper bites", "Snakebite"])
            lib.rerank = "http://127.0.0.1:9"  # unreachable: keep BM25 order
            self.assertEqual([p["title"] for p in lib.rerank_passages("q", list(ps))], ["Snakebite", "Pit viper bites"])
        finally:
            lib.rerank = ""


class TestAccuracyOptions(unittest.TestCase):
    PASSAGES = [
        {"title": "Snakebite", "text": "Keep the person calm and still. Remove rings and tight clothing before swelling starts."},
        {"title": "Pit viper bites", "text": "Keep the bitten limb at the level of the heart. Do not cut the wound or suck out venom."},
    ]

    def test_cite_check_moves_wrong_citation(self):
        reply = "Keep the bitten limb at the level of the heart [1]. Keep the person calm and still [1]."
        out, moved = librarian.check_citations(reply, self.PASSAGES)
        self.assertEqual(out, "Keep the bitten limb at the level of the heart [2]. Keep the person calm and still [1].")
        self.assertEqual(moved[0]["to"], 2)

    def test_cite_check_leaves_good_citations(self):
        reply = "Do not cut the wound or suck out venom [2]."
        self.assertEqual(librarian.check_citations(reply, self.PASSAGES), (reply, []))

    def test_quote_format_verified_and_moved(self):
        reply = ('- Keep the limb at heart level [1: "at the level of the heart"]\n'
                 '- Remove rings [1: "Remove rings and tight clothing"]\n'
                 '- Stay calm [2: "words that are nowhere"]')
        out, log = librarian.check_quotes(reply, self.PASSAGES)
        self.assertEqual(out, "- Keep the limb at heart level [2]\n- Remove rings [1]\n- Stay calm [2]")
        self.assertEqual([q["status"] for q in log], ["moved", "ok", "unverified"])


if __name__ == "__main__":
    unittest.main()
