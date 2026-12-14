from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
import fitz
f='assets/Bugout-Brain-C.pdf'
c=Canvas(f,pagesize=(420*mm,297*mm));c.setTitle("Bugout Brain   /   Packaging studies")
ink='#e8f5ff';ice='#83d7f6';bg='#0b2547';a='#ff9250';mid='#12375c';blue='#204d73'
def box(x,y,w,h,r=0,fill=mid,col=ink,l=.35):
 c.setStrokeColor(HexColor(col));c.setLineWidth(l);c.setFillColor(HexColor(fill));c.roundRect(x,y,w,h,r,fill=1,stroke=1)
def line(x,y,X,Y,col=ice,l=.25):
 c.setStrokeColor(HexColor(col));c.setLineWidth(l);c.line(x,y,X,Y)
def t(x,y,s,z=4,col=ink,font='Courier',center=False):
 c.saveState();c.translate(x,y);c.scale(1,-1);c.setFillColor(HexColor(col));c.setFont(font,z);(c.drawCentredString if center else c.drawString)(0,0,s);c.restoreState()
def dim(x,y,w,s,vert=False):
 c.saveState();c.translate(x,y)
 if vert:c.rotate(90)
 line(0,0,w,0,a,.6)
 for i in [0,w]:line(i,-5,i,5,a,.65);line(i-3,3,i+3,-3,a,.7)
 t(w/2,-4,s,8,a,'Courier-Bold',True);c.restoreState()
def start(i,title,notes,k=2):
 c.translate(0,297*mm);c.scale(mm,-mm);box(0,0,420,297,0,bg,bg)
 for x in range(0,421,5):line(x,0,x,297,'#183959',.17 if x%25==0 else .07)
 for y in range(0,298,5):line(0,y,420,y,'#183959',.17 if y%25==0 else .07)
 t(12,14,'BUGOUT BRAIN   /   01      +      PACKAGING STUDY     /     REV C',4,a,'Courier-Bold')
 t(12,30,title,10,ink,'Helvetica-Bold');t(362,27,'0%d / 04'%i,7,ice,'Courier-Bold')
 line(12,37,408,37);line(12,270,408,270);line(288,44,288,263)
 t(12,283,f'A3   /   1:{k} AT 100%   /   mm     +     CONCEPT ONLY     +     VERIFY ON SAMPLES BEFORE CUTTING',3.6)
 line(349,282,399,282,a,.8);t(349,278,'50 mm print check',3,a)
 for j,(head,body) in enumerate(notes):
  y=55+j*53;t(297,y,head,4.7,a,'Helvetica-Bold')
  for n,s in enumerate(body.split('|')):t(297,y+9+n*6,s,3.8)
 c.saveState();c.translate(19,52);c.scale(1/k,1/k)
def end():c.restoreState();c.showPage()
def label(x,y,s,z=9):t(x,y,s,z,ink,'Courier-Bold',True)
def case(w,h):
 box(0,0,w,h,24,bg,ink,1.6);box(7,7,w-14,h-14,19,mid,ice,1)
 for x in [40,w-88]:
  box(x,h-24,48,22,3,bg,ink,1);box(x+6,h-19,36,10,2,blue)
  box(x,2,48,12,2,blue)
 box(w/2-69,h-24,138,22,7,bg);box(w/2-53,h-19,106,13,5,blue)
start(1,'Transport  /  removable solar sleeve',[
('01   Stock shell','Apache 4800, black, SKU 64250.|515.9 x 393.7 x 187.3 outside.|Polypropylene with rubber seals.|IP65 applies to the case alone.'),
('02   Panel in transit','BigBlue SolarPowa 30, turned 90°.|307.8 x 202 x 37 folded.|Sleeve target: 330 x 225 clear.|Allow at least 42 internal depth.'),
('03   Retention','Two 25 wide wrap straps with|quick releases. Remove both to|open. Check ribs, handle, valve|and latch paths on a real shell.'),
('04   Height check','187.3 + 37 = 224.3 minimum before|fabric, padding and buckles.|Handle, latch and rib outlines|are illustrative throughout.')])
case(515.925,393.7);dim(0,-10,515.925,'515.9');dim(529,0,393.7,'393.7',True)
for x in [24,65,437,477]:box(x,28,14,328,4,blue)
box(88,79,340,235,12,blue,ice,1.3);box(93,84,330,225,9,mid);box(104.1,95.5,307.8,202,6,bg,ink,1)
for x in [145,346]:
 box(x,0,25,393.7,2,blue,ice,1);box(x-4,317,33,36,4,bg,a,1.5);box(x+2,326,21,7,1,a,a)
label(258,190,'BUGOUT BRAIN',20);label(258,211,'01   /   SOLAR   +   30 W');dim(104.1,282,307.8,'307.8');dim(397,95.5,202,'202',True);end()
start(2,'Interior  /  foam pocket layout',[
('01   Closed laptop','Latitude 5320 touch target.|305.7 x 207.5 x 16.96.|Pocket 312 x 214 at (20, 22).|Fit a fabric lift ribbon below.'),
('02   Power and charger','Bank slot 80 x 165 at (350, 20).|65 W slot 80 x 80 at (350, 212).|Select devices smaller than these|targets. Confirm USB-C PD output.'),
('03   Front channel','Two USB-C slots, each 148 x 57.|Start at (20, 250), (184, 250).|Use a compact folding-plug brick.|Minimum drawn web is 14 mm.'),
('04   Layout datum','Origin at rear left of nominal|454.0 x 327.0 interior. Pocket|sizes are proposals. Check taper,|corner radii and lid pressure.')])
c.translate(30,33);box(0,0,454.025,327.025,14,mid,ink,1.4);dim(0,-13,454,'454.0');dim(468,0,327,'327.0',True)
for x,y,w,h in [(20,22,312,214),(350,20,80,165),(350,212,80,80),(20,250,148,57),(184,250,148,57)]:box(x,y,w,h,7,bg,a,1)
box(23.15,25.25,305.7,207.5,6,blue,ink,1);box(153,222,46,19,3,a,a);label(176,121,'01  /  LATITUDE 5320',12);label(176,139,'305.7 x 207.5');dim(20,10,312,'312');dim(341,22,214,'214',True)
box(355,25,70,155,7,blue);label(390,106,'74 Wh');box(368,41,44,13,3,bg)
for i in range(4):box(373+i*9,45,5,5,1,ice)
box(357,219,66,66,9,blue);box(381,270,18,6,3,bg);label(390,251,'65 W')
for x in [49,213]:
 for i in range(4):box(x+i*3,256+i*3,89-i*6,45-i*6,22-i*3,bg)
 box(x+38,254,12,49,1,blue)
label(227,352,'FRONT   /   HANDLE SIDE');end()
start(3,'Protection  /  depth and lid storage',[
('01   Lid plan','A5 field guide, 210 x 148, in a|soft elastic sleeve. Allow 8 for|the guide and strap. Recess both|in lid foam away from the laptop.'),
('02   Section through bank','Nominal inside height 168.3.|Trial split: 45 lid + 123.3 base.|Measure true split and underside|of ribs before ordering foam.'),
('03   Base stack','Top pocket layer 45, spacer 58.3,|bottom cushion 20. Use fitted|foam risers to bring each device|flush. Check closure unloaded.'),
('04   Production choice','Buy the sealed shell. Cut foam|after test fitting. Print only|removable cable clips or jigs.|Avoid hard points over the LCD.')],2.5)
c.translate(70,0);box(0,0,454,327,15,mid,ink,1.5)
for i in range(12):line(16,20+i*26,438,20+i*26,blue,4)
box(122,89.5,210,148,3,bg,ink,1.2);label(227,154,'FIELD GUIDE',14);label(227,178,'A5   /   210 x 148')
for x in [138,300]:box(x,80,16,166,2,blue,a,1)
label(227,354,'FRONT SECTION   /   PROPOSED LAYERS',10)
for y,h,col in [(367,45,blue),(412,45,mid),(457,58.3,blue),(515.3,20,mid)]:box(0,y,454,h,0,col,ink,.9)
box(122,404,210,8,0,bg,a);box(23.15,412,305.7,16.96,1,bg,ice);box(355,412,70,32,2,bg,ice)
label(176,424,'LAPTOP');label(390,432,'BANK');label(176,448,'FOAM RISER');label(224,491,'SPACER  /  58.3');label(224,529,'PAD  /  20');dim(470,367,168.3,'168.3',True);dim(-17,367,45,'45',True);dim(-17,412,123.3,'123.3',True);end()
start(4,'Deployment  /  solar and workstation',[
('01   Unfold outdoors','SolarPowa 30 US version.|623 x 307.8 x 22.5 open.|Cell grid and folds schematic.|Keep the junction box dry.'),
('02   Charge separately','USB-C output up to 24 W.|Charge the bank in shade, then|use its laptop output. Validate|charge restart in passing clouds.'),
('03   Workstation','Remove computer from foam.|Use on a hard, ventilated surface.|Keyboard and trackpad integrated.|Touchscreen target. Test on Linux.'),
('04   Reference dimensions','Harbor Freight 64250 specs.|Dell 5320 Setup and Specifications,|Dimensions and weight.|BigBlue SolarPowa 30, US specs.')],2.5)
c.translate(20,12);box(0,0,623,307.8,8,bg,ink,1.4);dim(0,-10,623,'623');dim(637,0,307.8,'307.8',True)
for i in range(3):
 x=10+i*205
 for j in range(4):
  for k in range(6):box(x+j*48,11+k*48,45,45,3,blue,ice,.4)
 for u in range(16):line(x+5+12*u,11,x+5+12*u,296,ice,.16)
box(272,290,76,16,3,bg,a);label(310,301,'USB-C',8)
box(0,322,305.7,207.5,7,blue,ink,1.3)
for i in range(6):
 for j in range(15):box(12+j*19,338+i*18,16,15,2,bg)
box(95,454,115,67,4,mid);label(152,491,'TRACKPAD',10);box(479,365,70,155,7,blue);label(514,446,'BANK')
line(310,306,310,315,a,1.6);line(310,315,514,315,a,1.6);line(514,315,514,365,a,1.6);label(422,330,'CHARGE PATH',8);end()
c.save()
d=fitz.open(f)
for i,p in enumerate(d):
 p.get_pixmap(matrix=fitz.Matrix(1.6,1.6)).save(f'assets/{i+1}.png')
