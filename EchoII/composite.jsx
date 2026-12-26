var dir=File($.fileName).parent.fsName.replace(/\\/g,"/")+"/";
var logfile=File(dir+"ae-build.log");logfile.encoding="UTF-8";logfile.open("w");
function log(a){logfile.writeln(a);logfile.close();logfile.open("a")}
var fps=30, lengthF=8976, W=1920,H=864,ivory=[.956,.935,.873],verm=[.988,.258,.081],dim=[.75,.73,.68],bk=[.019,.025,.03];
var titleFont="BodoniMT",serif="Garamond-Italic",mono="Consolas",sans="CenturyGothic";
var labels=["SOUNDING","IMMERSION","INCUBATION","THE CHOIR","RUPTURE","AFTERIMAGE"], numerals=["I","II","III","IV","V","VI"];
var phrases=["The inland sea","A bell below the waterline","The living alphabet","A hymn without a mouth","The vault comes apart","What the salt kept"];
var p,master,graphics,folder;
function trim(l,b,e){l.startTime=b/fps;l.inPoint=b/fps;l.outPoint=e/fps;return l}
function move(l,x,y,dx,dy,b,e){
 var xy=l.property("ADBE Transform Group").property("ADBE Position");
 xy.setValueAtTime(b/fps,[x-dx,y-dy]);xy.setValueAtTime((b+Math.min(5,(e-b)*.3))/fps,[x-dx*.19,y-dy*.18]);xy.setValueAtTime((e-1)/fps,[x,y])
}
function type(c,b,e,str,font,sz,x,y,track,col,dx,dy){
 var l=trim(c.layers.addText(str),b,e),src=l.property("ADBE Text Properties").property("ADBE Text Document"),d=src.value;
 d.font=font; d.fontSize=sz;d.tracking=track;d.fillColor=col;d.justification=ParagraphJustification.CENTER_JUSTIFY;src.setValue(d);
 var r=l.sourceRectAtTime(b/fps,false);l.anchorPoint.setValue([r.left+r.width/2,r.top+r.height/2]);move(l,x,y,dx||0,dy||0,b,e);return l
}
function shape(c,b,e,x,y,w,h,col,stroke,name){
 var l=trim(c.layers.addShape(),b,e);l.name=name;
 var g=l.property("ADBE Root Vectors Group");
 if(stroke){
  var circle=g.addProperty("ADBE Vector Shape - Ellipse");circle.property("ADBE Vector Ellipse Size").setValue([w,h]);
  var pen=g.addProperty("ADBE Vector Graphic - Stroke");pen.property("ADBE Vector Stroke Color").setValue(col);pen.property("ADBE Vector Stroke Width").setValue(stroke);
 }else{
  var rect=g.addProperty("ADBE Vector Shape - Rect");rect.property("ADBE Vector Rect Size").setValue([w,h]);
  var fill=g.addProperty("ADBE Vector Graphic - Fill");fill.property("ADBE Vector Fill Color").setValue(col)
 }
 l.position.setValue([x,y]);return l
}
function scale(l,b,e,z,end){l.scale.setValueAtTime(b/fps,[z,z]);l.scale.setValueAtTime((e-1)/fps,[end,end])}
function fade(l,b,e,f){l.opacity.setValueAtTime(b/fps,0);l.opacity.setValueAtTime((b+f)/fps,100);l.opacity.setValueAtTime((e-1-f)/fps,100);l.opacity.setValueAtTime((e-1)/fps,0)}
function glyph(c,b,e,x,y,s){
 for(var j=0;j<3;j++){var d=shape(c,b+j,e,x,y,s*(1+.12*j),s*(1+.12*j),j===1?verm:ivory,1.4,"Resonance");scale(d,b+j,e,78-j*8,103+j*9)}
}
function mark(c,b,e,i){
 var g=type(c,b,e,labels[i],titleFont,112,960,435,66,ivory,0,24);
 scale(g,b,e,96,104);
 type(c,b+1,e-2,"CHAPTER     "+numerals[i],mono,19,960,252,320,dim,-31);
 type(c,b+3,e,phrases[i],serif,37,960,598,5,ivory,35);
 for(var side=-1;side<=1;side+=2){
  var l=shape(c,b+1,e,960+side*203,252,95,2,verm,0,"Rule");scale(l,b+1,e,12,116);
  type(c,b+2,e,side===1?" )":"( ",serif,79,960+side*742,435,0,ivory,side*94);
 }
}
function mainTitle(c,b,e){
 for(var i=0;i<5;i++){
  var d=shape(c,b+i,e,960,436,130+i*33,535+i*27,i===2?verm:dim,i===2?1.9:1.05,"Oscillation "+i);
  d.rotation.setValueAtTime((b+i)/30,-41+i*11);d.rotation.setValueAtTime((e-1)/30,39-i*13);
 }
 var l=type(c,b,e,"ANGEL",titleFont,210,499,424,-50,ivory,-240,-22);scale(l,b,e,108,101);
 l=type(c,b+1,e,"ECHO",titleFont,210,1392,424,-50,ivory,240,22);scale(l,b,e,108,101);
 type(c,b+4,e,"S I L E N T R O O M",sans,24,960,91,212,ivory,0,13);
 type(c,b+4,e,"T H E    L I S T E N I N G    M A C H I N E",mono,15,960,775,115,ivory,0,-10);
 glyph(c,b+3,e,960,435,49);
}
function note(c,b,e,str){var l=type(c,b,e,str,serif,45,960,697,9,ivory,0,10);if(e-b>18)fade(l,b,e,3)}
function stamp(c,b,e,str,k){
 if(k%3===0){
  type(c,b,e,str.toUpperCase(),mono,20,960,435,310,ivory,55);
  shape(c,b+1,e,960,466,150,2,verm,0,"Witness")
 }else if(k%3===1){
  type(c,b,e,str,serif,95,960,436,-15,ivory,0,-54);
  type(c,b+1,e,"FIG.    "+("00"+k).slice(-3),mono,18,960,327,180,verm,-30);
 }else{
  type(c,b,e,str.toUpperCase(),sans,17,331,689,191,ivory,65);
  type(c,b,e,"PL. "+("00"+k).slice(-3),mono,17,1620,689,150,ivory,-56);
  shape(c,b,e,331,655,102,2,verm,0,"Legend");
 }
}
function endTitle(c,b,e){
 var a=type(c,b,e,"Angel Echo",serif,101,960,409,9,ivory,0,18);fade(a,b,e,19);
 var l=type(c,b+8,e,"S I L E N T R O O M",mono,17,960,524,187,ivory,0,-10);fade(l,b+8,e,19)
}
function queue(c,file){
 var q=p.renderQueue.items.add(c);q.outputModule(1).applyTemplate("高品质");q.outputModule(1).file=File(dir+file+".mov");return q
}
function build(demo){
 p=app.project;
 var owned=p.file && p.file.parent.fsName===File($.fileName).parent.fsName && /^(test|Types|Proof_II|Echo_II)\.aep$/i.test(p.file.name);
 if((p.numItems||p.file||p.dirty)&&!owned)throw Error("Other project active");
 if(owned && p.dirty && p.file.name!="test.aep" && p.file.name!="Proof_II.aep")throw Error("Project modified");
 if(owned)p.close(CloseOptions.DO_NOT_SAVE_CHANGES);
 p=app.newProject();p.bitsPerChannel=8;p.expressionEngine="javascript-1.0";
 if(demo){
  var co=p.items.addComp("Print tests",W,H,1,2,30);
  mainTitle(co,0,30);mark(co,30,60,2);var q=queue(co,"proof-type");
  p.save(File(dir+"Proof_II.aep"));log("Rendering proof");p.renderQueue.render();log(q.status);return
 }
 finish();
}
function finish(){
 var shots=[[0, 13, 0, "Z", "", "", 0, ""], [13, 75, 0, "A0", "chapter", "Sounding", 1, ""], [75, 113, 0, "15", "note", "For sixty years the lake lay dry.", 2, ""], [113, 151, 0, "A2", "stamp", "Salina", 3, "atlas"], [151, 179, 0, "16", "", "", 4, ""], [179, 189, 0, "A1", "stamp", "Receiver", 5, ""], [189, 226, 0, "@Transport", "", "", 6, ""], [226, 260, 0, "F0", "stamp", "seismograph", 7, ""], [260, 264, 0, "C4", "", "", 7, "flash"], [264, 302, 0, "A4", "", "", 8, ""], [302, 326, 0, "F4", "", "", 9, "atlas"], [326, 354, 0, "@Probe", "", "", 10, ""], [354, 378, 0, "F2", "", "", 11, ""], [378, 402, 0, "@Transport", "stamp", "return", 12, ""], [402, 430, 0, "A3", "", "", 13, "atlas"], [430, 449, 0, "V0", "", "", 14, ""], [449, 454, 0, "S4", "", "", 14, "flash"], [454, 492, 0, "@Transport", "", "", 15, ""], [492, 506, 0, "S0", "", "", 16, "wet"], [506, 520, 0, "F3", "stamp", "Plate negative", 17, "atlas"], [520, 530, 0, "P1", "", "", 18, ""], [530, 544, 0, "L6", "", "", 19, ""], [544, 558, 0, "4", "", "", 20, ""], [558, 591, 0, "@Probe", "", "", 21, "flare"], [591, 606, 0, "Z", "", "", 22, ""], [606, 634, 0, "F5", "title", "ANGEL ECHO", 23, "logo"], [634, 643, 0, "F1", "", "", 24, "logo"], [643, 658, 0, "@Probe", "", "", 25, "logo"], [658, 681, 0, "A3", "", "", 26, ""], [681, 714, 0, "@Ear", "", "", 27, ""], [714, 733, 0, "L1", "", "", 28, ""], [733, 757, 0, "XA1", "", "", 29, ""], [757, 771, 0, "6", "stamp", "pressure", 30, "atlas"], [771, 795, 0, "C0", "", "", 31, ""], [795, 833, 0, "C1", "note", "At thirty fathoms we heard rain.", 32, ""], [833, 861, 0, "20", "", "", 33, ""], [861, 871, 0, "@Causeway", "", "", 34, ""], [871, 899, 0, "@Probe", "", "", 35, "flare"], [899, 908, 0, "19", "stamp", "the shaft", 36, "atlas"], [908, 942, 0, "C2", "", "", 37, ""], [942, 946, 0, "B0", "", "", 37, "flash"], [946, 975, 0, "@Nave", "", "", 38, ""], [975, 984, 0, "L0", "", "", 39, ""], [984, 998, 0, "P4", "", "", 40, "wet"], [998, 1036, 0, "@Transport", "stamp", "reel B", 41, ""], [1036, 1046, 0, "V4", "", "", 42, ""], [1046, 1060, 0, "2", "", "", 43, "atlas"], [1060, 1070, 0, "B4", "", "", 44, ""], [1070, 1089, 0, "@Seraph", "", "", 45, "detail"], [1089, 1098, 0, "S4", "", "", 46, "wet"], [1098, 1112, 0, "V5", "", "", 47, ""], [1112, 1131, 0, "XA0", "stamp", "witness", 48, ""], [1131, 1136, 0, "V3", "", "", 48, "flash"], [1136, 1150, 0, "@Transport", "", "", 49, ""], [1150, 1160, 0, "P6", "", "", 50, ""], [1160, 1183, 0, "V0", "", "", 51, ""], [1183, 1188, 0, "S1", "", "", 51, "flash"], [1188, 1212, 0, "Z", "", "", 52, ""], [1212, 1240, 1, "C4", "chapter", "Immersion", 53, ""], [1240, 1268, 1, "@Probe", "", "", 54, "flare"], [1268, 1287, 1, "L2", "", "", 55, ""], [1287, 1314, 1, "C5", "stamp", "a bell", 56, ""], [1314, 1330, 1, "P8", "", "", 57, ""], [1330, 1349, 1, "V2", "", "", 58, "wet"], [1349, 1364, 1, "XC1", "", "", 59, ""], [1364, 1384, 1, "V6", "", "", 60, ""], [1384, 1387, 1, "V0", "", "", 60, "flash"], [1387, 1416, 1, "18", "stamp", "drift", 61, "atlas"], [1416, 1430, 1, "@Nave", "", "", 62, ""], [1430, 1439, 1, "C3", "", "", 63, ""], [1439, 1453, 1, "P9", "", "", 64, "wet"], [1453, 1468, 1, "@Causeway", "", "", 65, ""], [1468, 1489, 1, "V4", "stamp", "fault", 66, ""], [1489, 1495, 1, "X9", "", "", 66, "flash"], [1495, 1514, 1, "12", "", "", 67, "atlas"], [1514, 1525, 1, "X6", "", "", 68, ""], [1525, 1557, 1, "L0", "", "", 69, ""], [1557, 1572, 1, "P10", "", "", 70, "wet"], [1572, 1590, 1, "S0", "", "", 71, ""], [1590, 1605, 1, "9", "", "", 72, ""], [1605, 1610, 1, "V3", "", "", 72, "flash"], [1610, 1624, 1, "XC5", "stamp", "no air", 73, "wet"], [1624, 1633, 1, "L3", "", "", 74, ""], [1633, 1652, 1, "V7", "", "", 75, ""], [1652, 1667, 1, "@Ear", "", "", 76, "detail"], [1667, 1704, 1, "L1", "", "", 77, ""], [1704, 1733, 1, "P12", "", "", 78, ""], [1733, 1742, 1, "C2", "stamp", "umbilicus", 79, "atlas"], [1742, 1757, 1, "@Probe", "", "", 80, ""], [1757, 1775, 1, "V5", "", "", 81, ""], [1775, 1785, 1, "L4", "", "", 82, ""], [1785, 1804, 1, "11", "", "", 83, "atlas"], [1804, 1818, 1, "P13", "", "", 84, ""], [1818, 1832, 1, "P14", "", "", 85, "wet"], [1832, 1847, 1, "@Nave", "", "", 86, ""], [1847, 1856, 1, "V6", "", "", 87, ""], [1856, 1889, 1, "10", "note", "Something was breathing in the stone.", 88, "atlas"], [1889, 1894, 1, "S0", "", "", 88, "flash"], [1894, 1913, 1, "V2", "", "", 89, ""], [1913, 1933, 1, "B1", "stamp", "egg", 90, ""], [1933, 1945, 1, "P15", "", "", 91, "wet"], [1945, 1950, 1, "20", "", "", 91, "flash"], [1950, 1970, 1, "X9", "", "", 92, ""], [1970, 1979, 1, "C4", "", "", 93, ""], [1979, 2003, 1, "L6", "", "", 94, ""], [2003, 2026, 1, "@Probe", "", "", 95, ""], [2026, 2046, 1, "S0", "stamp", "below", 96, ""], [2046, 2064, 1, "@Ear", "", "", 97, ""], [2064, 2074, 1, "@Causeway", "", "", 98, ""], [2074, 2093, 1, "B0", "", "", 99, "atlas"], [2093, 2107, 1, "V7", "stamp", "vibration", 100, "wet"], [2107, 2121, 1, "XC2", "", "", 101, ""], [2121, 2141, 1, "3", "", "", 102, "atlas"], [2141, 2155, 1, "P2", "", "", 103, "wet"], [2155, 2173, 1, "V4", "", "", 104, ""], [2173, 2178, 1, "P12", "", "", 104, "flash"], [2178, 2197, 1, "J3", "stamp", "brine", 105, ""], [2197, 2216, 1, "L2", "", "", 106, ""], [2216, 2225, 1, "P6", "", "", 107, ""], [2225, 2234, 1, "X12", "", "", 108, ""], [2234, 2273, 1, "B3", "note", "We found the first pair of wings.", 109, "atlas"], [2273, 2296, 1, "P9", "", "", 110, ""], [2296, 2301, 1, "33", "", "", 110, "flash"], [2301, 2311, 1, "V1", "", "", 111, ""], [2311, 2329, 1, "L3", "", "", 112, ""], [2329, 2339, 1, "B2", "stamp", "a gill", 113, ""], [2339, 2349, 1, "V3", "", "", 114, ""], [2349, 2363, 1, "B5", "", "", 115, "atlas"], [2363, 2368, 1, "S4", "", "", 115, "flash"], [2368, 2382, 1, "P7", "", "", 116, ""], [2382, 2391, 1, "X10", "", "", 117, ""], [2391, 2410, 1, "L5", "", "", 118, ""], [2410, 2424, 1, "S0", "stamp", "incubate", 119, ""], [2424, 2453, 2, "5", "chapter", "Incubation", 120, ""], [2453, 2481, 2, "@Seraph", "", "", 121, "detail"], [2481, 2500, 2, "X5", "", "", 122, ""], [2500, 2519, 2, "V7", "", "", 123, ""], [2519, 2533, 2, "B0", "", "", 124, "atlas"], [2533, 2562, 2, "@Ear", "stamp", "spiral", 125, "flare"], [2562, 2576, 2, "P5", "", "", 126, ""], [2576, 2601, 2, "P10", "", "", 127, "wet"], [2601, 2604, 2, "X10", "", "", 127, "flash"], [2604, 2619, 2, "J0", "stamp", "the ear", 128, ""], [2619, 2628, 2, "L4", "", "", 129, ""], [2628, 2642, 2, "XB2", "", "", 130, "wet"], [2642, 2652, 2, "S2", "", "", 131, ""], [2652, 2671, 2, "L0", "", "", 132, ""], [2671, 2685, 2, "P14", "", "", 133, "wet"], [2685, 2699, 2, "8", "stamp", "flight", 134, "atlas"], [2699, 2723, 2, "XB4", "", "", 135, ""], [2723, 2728, 2, "P9", "", "", 135, "flash"], [2728, 2761, 2, "@Causeway", "", "", 136, ""], [2761, 2770, 2, "@Ear", "", "", 137, "detail"], [2770, 2784, 2, "X1", "", "", 138, ""], [2784, 2803, 2, "L2", "", "", 139, ""], [2803, 2818, 2, "P11", "stamp", "a spine", 140, ""], [2818, 2822, 2, "V3", "", "", 140, "flash"], [2822, 2842, 2, "@Ear", "", "", 141, ""], [2842, 2855, 2, "J1", "", "", 142, "atlas"], [2855, 2865, 2, "2", "", "", 143, "lith"], [2865, 2879, 2, "P13", "", "", 144, ""], [2879, 2902, 2, "B1", "note", "Every chamber held a smaller sea.", 145, "atlas"], [2902, 2908, 2, "V6", "", "", 145, "flash"], [2908, 2917, 2, "V6", "", "", 146, ""], [2917, 2945, 2, "@Nave", "", "", 147, ""], [2945, 2955, 2, "P8", "", "", 148, "wet"], [2955, 2969, 2, "XB1", "stamp", "larva", 149, ""], [2969, 2979, 2, "P15", "", "", 150, ""], [2979, 2998, 2, "L5", "", "", 151, ""], [2998, 3012, 2, "P0", "", "", 152, ""], [3012, 3017, 2, "V2", "", "", 152, "flash"], [3017, 3031, 2, "S4", "", "", 153, ""], [3031, 3045, 2, "22", "stamp", "relic", 154, "atlas"], [3045, 3064, 2, "V0", "", "", 155, ""], [3064, 3083, 2, "P7", "", "", 156, ""], [3083, 3087, 2, "P9", "", "", 156, "flash"], [3087, 3106, 2, "X3", "", "", 157, "wet"], [3106, 3126, 2, "@Ear", "", "", 158, ""], [3126, 3140, 2, "L1", "", "", 159, ""], [3140, 3168, 2, "24", "", "", 160, ""], [3168, 3173, 2, "S2", "", "", 160, "flash"], [3173, 3182, 2, "J2", "stamp", "specimen", 161, "atlas"], [3182, 3196, 2, "S2", "", "", 162, ""], [3196, 3205, 2, "P9", "", "", 163, "wet"], [3205, 3220, 2, "V4", "", "", 164, ""], [3220, 3234, 2, "XB3", "", "", 165, ""], [3234, 3258, 2, "@Seraph", "", "", 166, "flare"], [3258, 3277, 2, "V5", "", "", 167, ""], [3277, 3287, 2, "P14", "", "", 168, ""], [3287, 3301, 2, "B3", "stamp", "Artemia", 169, "lith"], [3301, 3334, 2, "L0", "", "", 170, ""], [3334, 3348, 2, "P12", "", "", 171, ""], [3348, 3372, 2, "XB5", "", "", 172, "wet"], [3372, 3376, 2, "P12", "", "", 172, "flash"], [3376, 3391, 2, "S0", "", "", 173, ""], [3391, 3410, 2, "11", "stamp", "Balaena", 174, "atlas"], [3410, 3433, 2, "V1", "", "", 175, "wet"], [3433, 3438, 2, "XH0", "", "", 175, "flash"], [3438, 3448, 2, "3", "", "", 176, "lith"], [3448, 3457, 2, "P8", "", "", 177, ""], [3457, 3471, 2, "@Causeway", "", "", 178, ""], [3471, 3486, 2, "V6", "", "", 179, ""], [3486, 3505, 2, "J4", "stamp", "touch", 180, ""], [3505, 3523, 2, "P4", "", "", 181, "wet"], [3523, 3528, 2, "V0", "", "", 181, "flash"], [3528, 3542, 2, "B5", "", "", 182, "lith"], [3542, 3552, 2, "V2", "", "", 183, ""], [3552, 3561, 2, "@Ear", "", "", 184, ""], [3561, 3571, 2, "L3", "", "", 185, ""], [3571, 3580, 2, "XB0", "stamp", "canal", 186, ""], [3580, 3599, 2, "P10", "", "", 187, "wet"], [3599, 3609, 2, "S2", "", "", 188, ""], [3609, 3620, 2, "V4", "", "", 189, ""], [3620, 3623, 2, "V0", "", "", 189, "flash"], [3623, 3637, 2, "Z", "", "", 190, ""], [3637, 3713, 3, "@Nave", "chapter", "The Choir", 191, ""], [3713, 3751, 3, "17", "", "", 192, ""], [3751, 3789, 3, "@Seraph", "", "", 193, "detail"], [3789, 3827, 3, "D3", "stamp", "ligature", 194, "atlas"], [3827, 3864, 3, "G3", "note", "No one was singing.", 195, ""], [3864, 3902, 3, "L1", "", "", 196, ""], [3902, 3940, 3, "D1", "", "", 197, ""], [3940, 4016, 3, "D4", "note", "The sound came from below the salt.", 198, ""], [4016, 4054, 3, "V0", "", "", 199, "wet"], [4054, 4092, 3, "@Nave", "", "", 200, ""], [4092, 4135, 3, "D0", "", "", 201, ""], [4135, 4168, 3, "P12", "stamp", "unison", 202, "wet"], [4168, 4191, 3, "G2", "", "", 203, ""], [4191, 4210, 3, "XD2", "", "", 204, ""], [4210, 4215, 3, "X37", "", "", 204, "flash"], [4215, 4243, 3, "G0", "", "", 205, ""], [4243, 4272, 3, "C3", "", "", 206, ""], [4272, 4296, 3, "@Nave", "", "", 207, "flare"], [4296, 4319, 3, "P13", "stamp", "organ", 208, "wet"], [4319, 4333, 3, "L5", "", "", 209, ""], [4333, 4362, 3, "25", "", "", 210, ""], [4362, 4390, 3, "G1", "", "", 211, "atlas"], [4390, 4395, 3, "P8", "", "", 211, "flash"], [4395, 4404, 3, "P11", "", "", 212, ""], [4404, 4414, 3, "D5", "", "", 213, ""], [4414, 4433, 3, "V1", "", "", 214, "wet"], [4433, 4438, 3, "S0", "", "", 214, "flash"], [4438, 4471, 3, "@Nave", "", "", 215, ""], [4471, 4490, 3, "V4", "", "", 216, ""], [4490, 4494, 3, "X5", "", "", 216, "flash"], [4494, 4513, 3, "XD4", "stamp", "procession", 217, "wet"], [4513, 4528, 3, "@Ear", "", "", 218, ""], [4528, 4547, 3, "@Transport", "", "", 219, ""], [4547, 4561, 3, "16", "stamp", "listening", 220, "atlas"], [4561, 4580, 3, "L4", "", "", 221, ""], [4580, 4608, 3, "G4", "", "", 222, ""], [4608, 4622, 3, "V7", "", "", 223, "wet"], [4622, 4646, 3, "XC3", "", "", 224, ""], [4646, 4660, 3, "V6", "", "", 225, ""], [4660, 4679, 3, "23", "note", "On the seventh day, the tape ran backwards.", 226, ""], [4679, 4684, 3, "V0", "", "", 226, "flash"], [4684, 4698, 3, "G5", "", "", 227, ""], [4698, 4712, 3, "F5", "", "", 228, "atlas"], [4712, 4722, 3, "@Seraph", "", "", 229, "detail"], [4722, 4736, 3, "L0", "", "", 230, ""], [4736, 4755, 3, "@Transport", "stamp", "orbit", 231, ""], [4755, 4769, 3, "F4", "", "", 232, ""], [4769, 4774, 3, "P8", "", "", 232, "flash"], [4774, 4783, 3, "P5", "", "", 233, ""], [4783, 4793, 3, "@Probe", "", "", 234, ""], [4793, 4802, 3, "F3", "", "", 235, "atlas"], [4802, 4812, 3, "V2", "", "", 236, ""], [4812, 4840, 3, "@Transport", "stamp", "quarantine", 237, ""], [4840, 4849, 3, "Z", "", "", 238, ""], [4849, 4864, 4, "D0", "chapter", "Rupture", 239, ""], [4864, 4888, 4, "@Nave", "", "", 240, "flare"], [4888, 4921, 4, "P0", "", "", 241, "wet"], [4921, 4926, 4, "C3", "", "", 241, "flash"], [4926, 4944, 4, "L1", "", "", 242, ""], [4944, 4963, 4, "X19", "", "", 243, "lith"], [4963, 4987, 4, "P7", "", "", 244, "wet"], [4987, 4992, 4, "3", "", "", 244, "flash"], [4992, 5002, 4, "H0", "stamp", "breach", 245, "wet"], [5002, 5020, 4, "28", "", "", 246, ""], [5020, 5039, 4, "P11", "", "", 247, "wet"], [5039, 5053, 4, "V5", "", "", 248, ""], [5053, 5068, 4, "XD0", "", "", 249, "lith"], [5068, 5077, 4, "L4", "", "", 250, ""], [5077, 5087, 4, "P10", "", "", 251, ""], [5087, 5110, 4, "V0", "", "", 252, "lith"], [5110, 5115, 4, "C3", "", "", 252, "flash"], [5115, 5139, 4, "26", "stamp", "ash", 253, "atlas"], [5139, 5148, 4, "P6", "", "", 254, ""], [5148, 5153, 4, "F4", "", "", 254, "flash"], [5153, 5167, 4, "X25", "", "", 255, "lith"], [5167, 5186, 4, "V1", "", "", 256, "wet"], [5186, 5205, 4, "L3", "", "", 257, ""], [5205, 5214, 4, "27", "stamp", "tension", 258, ""], [5214, 5229, 4, "P3", "", "", 259, "wet"], [5229, 5243, 4, "@Causeway", "", "", 260, ""], [5243, 5262, 4, "P14", "", "", 261, "lith"], [5262, 5266, 4, "V7", "", "", 261, "flash"], [5266, 5281, 4, "V2", "", "", 262, "wet"], [5281, 5305, 4, "X27", "", "", 263, ""], [5305, 5333, 4, "H1", "note", "The line went dead.", 264, ""], [5333, 5342, 4, "30", "", "", 265, "atlas"], [5342, 5362, 4, "S0", "stamp", "rising", 266, ""], [5362, 5375, 4, "V7", "", "", 267, "lith"], [5375, 5380, 4, "F3", "", "", 267, "flash"], [5380, 5389, 4, "V6", "", "", 268, "wet"], [5389, 5399, 4, "X16", "", "", 269, ""], [5399, 5418, 4, "L2", "", "", 270, ""], [5418, 5423, 4, "C5", "", "", 270, "flash"], [5423, 5438, 4, "29", "", "", 271, "wet"], [5438, 5456, 4, "P2", "", "", 272, ""], [5456, 5470, 4, "31", "", "", 273, "atlas"], [5470, 5485, 4, "L5", "", "", 274, ""], [5485, 5508, 4, "P12", "", "", 275, ""], [5508, 5513, 4, "P4", "", "", 275, "flash"], [5513, 5532, 4, "H3", "stamp", "overload", 276, ""], [5532, 5551, 4, "XF1", "", "", 277, "wet"], [5551, 5570, 4, "P1", "", "", 278, ""], [5570, 5593, 4, "V4", "", "", 279, "lith"], [5593, 5598, 4, "S0", "", "", 279, "flash"], [5598, 5608, 4, "33", "", "", 280, "atlas"], [5608, 5622, 4, "@Causeway", "", "", 281, ""], [5622, 5631, 4, "P13", "", "", 282, "lith"], [5631, 5646, 4, "V0", "", "", 283, "wet"], [5646, 5655, 4, "@Transport", "stamp", "erase", 284, ""], [5655, 5678, 4, "P9", "", "", 285, "lith"], [5678, 5683, 4, "P10", "", "", 285, "flash"], [5683, 5702, 4, "L0", "", "", 286, ""], [5702, 5712, 4, "@Seraph", "", "", 287, ""], [5712, 5731, 4, "S2", "", "", 288, "lith"], [5731, 5736, 4, "19", "", "", 288, "flash"], [5736, 5759, 4, "32", "", "", 289, "atlas"], [5759, 5773, 4, "19", "", "", 290, "wet"], [5773, 5797, 4, "V2", "", "", 291, "lith"], [5797, 5807, 4, "P5", "", "", 292, "wet"], [5807, 5835, 4, "@Transport", "stamp", "spool", 293, ""], [5835, 5844, 4, "P11", "", "", 294, "lith"], [5844, 5854, 4, "V6", "", "", 295, "wet"], [5854, 5859, 4, "XD1", "", "", 295, "flash"], [5859, 5873, 4, "20", "", "", 296, "atlas"], [5873, 5892, 4, "S0", "", "", 297, "lith"], [5892, 5911, 4, "@Probe", "", "", 298, ""], [5911, 5939, 4, "H4", "", "", 299, "wet"], [5939, 5949, 4, "XC0", "stamp", "escape", 300, "lith"], [5949, 5963, 4, "P7", "", "", 301, "wet"], [5963, 5968, 4, "V7", "", "", 301, "flash"], [5968, 5987, 4, "@Causeway", "", "", 302, ""], [5987, 6016, 4, "H5", "", "", 303, ""], [6016, 6024, 4, "L4", "", "", 304, ""], [6024, 6034, 4, "V7", "", "", 305, ""], [6034, 6053, 4, "X30", "", "", 306, "lith"], [6053, 6062, 4, "H2", "stamp", "release", 307, "wet"], [6062, 6077, 4, "35", "", "", 308, "atlas"], [6077, 6095, 4, "P15", "", "", 309, "lith"], [6095, 6100, 4, "V6", "", "", 309, "flash"], [6100, 6110, 4, "L3", "", "", 310, ""], [6110, 6129, 4, "X28", "", "", 311, ""], [6129, 6138, 4, "V6", "", "", 312, "lith"], [6138, 6157, 4, "V2", "", "", 313, "wet"], [6157, 6167, 4, "X31", "", "", 314, ""], [6167, 6190, 4, "J5", "stamp", "fork", 315, ""], [6190, 6209, 4, "P4", "", "", 316, "wet"], [6209, 6214, 4, "P15", "", "", 316, "flash"], [6214, 6233, 4, "S0", "", "", 317, ""], [6233, 6242, 4, "@Seraph", "", "", 318, "detail"], [6242, 6252, 4, "37", "", "", 319, "wet"], [6252, 6266, 4, "L1", "", "", 320, ""], [6266, 6290, 4, "X33", "", "", 321, "lith"], [6290, 6323, 4, "P2", "", "", 322, "wet"], [6323, 6328, 4, "P3", "", "", 322, "flash"], [6328, 6346, 4, "V7", "", "", 323, ""], [6346, 6356, 4, "X23", "stamp", "temple", 324, "lith"], [6356, 6366, 4, "S4", "", "", 325, "wet"], [6366, 6384, 4, "38", "", "", 326, "atlas"], [6384, 6403, 4, "@Nave", "", "", 327, ""], [6403, 6413, 4, "P6", "", "", 328, "wet"], [6413, 6422, 4, "V0", "", "", 329, ""], [6422, 6441, 4, "@Seraph", "", "", 330, "flare"], [6441, 6451, 4, "L5", "", "", 331, ""], [6451, 6474, 4, "X26", "", "", 332, ""], [6474, 6479, 4, "V0", "", "", 332, "flash"], [6479, 6503, 4, "@Causeway", "", "", 333, ""], [6503, 6517, 4, "40", "stamp", "iris", 334, "wet"], [6517, 6531, 4, "P13", "", "", 335, ""], [6531, 6536, 4, "P14", "", "", 335, "flash"], [6536, 6555, 4, "S2", "", "", 336, "lith"], [6555, 6565, 4, "V4", "", "", 337, "wet"], [6565, 6579, 4, "X35", "", "", 338, ""], [6579, 6593, 4, "P9", "", "", 339, "lith"], [6593, 6612, 4, "D1", "", "", 340, "wet"], [6612, 6626, 4, "L2", "", "", 341, ""], [6626, 6636, 4, "V1", "", "", 342, "lith"], [6636, 6645, 4, "41", "stamp", "mask", 343, "wet"], [6645, 6669, 4, "XJ5", "", "", 344, ""], [6669, 6678, 4, "S4", "", "", 345, "lith"], [6678, 6683, 4, "X27", "", "", 345, "flash"], [6683, 6707, 4, "42", "", "", 346, "atlas"], [6707, 6726, 4, "V3", "", "", 347, ""], [6726, 6744, 4, "@Ear", "", "", 348, ""], [6744, 6763, 4, "XG0", "note", "All the mouths opened at once.", 349, "wet"], [6763, 6782, 4, "X37", "stamp", "herald", 350, ""], [6782, 6792, 4, "V6", "", "", 351, "lith"], [6792, 6796, 4, "P1", "", "", 351, "flash"], [6796, 6811, 4, "39", "", "", 352, "atlas"], [6811, 6820, 4, "S0", "", "", 353, ""], [6820, 6839, 4, "V7", "", "", 354, "lith"], [6839, 6858, 4, "@Seraph", "", "", 355, "flare"], [6858, 6882, 4, "X38", "", "", 356, ""], [6882, 6886, 4, "X10", "", "", 356, "flash"], [6886, 6896, 4, "XH0", "", "", 357, "lith"], [6896, 6910, 4, "P14", "", "", 358, "wet"], [6910, 6924, 4, "D5", "stamp", "awake", 359, "wet"], [6924, 6934, 4, "V4", "", "", 360, "lith"], [6934, 6953, 4, "X40", "", "", 361, "wet"], [6953, 6972, 4, "P0", "", "", 362, ""], [6972, 6986, 4, "D4", "", "", 363, "atlas"], [6986, 6991, 4, "B2", "", "", 363, "flash"], [6991, 7010, 4, "@Seraph", "", "", 364, ""], [7010, 7029, 4, "V2", "", "", 365, ""], [7029, 7038, 4, "XJ0", "", "", 366, "lith"], [7038, 7048, 4, "P10", "", "", 367, "wet"], [7048, 7057, 4, "X41", "", "", 368, ""], [7057, 7066, 4, "L5", "", "", 369, ""], [7066, 7086, 4, "8", "stamp", "flight", 370, "wet"], [7086, 7100, 4, "P12", "", "", 371, ""], [7100, 7123, 4, "@Causeway", "", "", 372, ""], [7123, 7142, 4, "P4", "", "", 373, "wet"], [7142, 7161, 4, "XG3", "", "", 374, ""], [7161, 7171, 4, "S4", "", "", 375, "lith"], [7171, 7176, 4, "X16", "", "", 375, "flash"], [7176, 7189, 4, "@Seraph", "", "", 376, "detail"], [7189, 7199, 4, "D3", "", "", 377, "atlas"], [7199, 7213, 4, "S0", "", "", 378, "lith"], [7213, 7223, 4, "V7", "stamp", "aftershock", 379, "wet"], [7223, 7228, 4, "X33", "", "", 379, "flash"], [7228, 7237, 4, "L3", "", "", 380, ""], [7237, 7246, 4, "XD1", "", "", 381, "lith"], [7246, 7256, 4, "XH2", "", "", 382, "wet"], [7256, 7265, 4, "P6", "", "", 383, ""], [7265, 7275, 4, "Z", "", "", 384, ""], [7275, 7351, 5, "E0", "chapter", "Afterimage", 385, ""], [7351, 7389, 5, "44", "", "", 386, "atlas"], [7389, 7422, 5, "V6", "", "", 387, ""], [7422, 7426, 5, "XF4", "", "", 387, "flash"], [7426, 7465, 5, "45", "", "", 388, ""], [7465, 7502, 5, "L2", "stamp", "cell", 389, ""], [7502, 7545, 5, "46", "", "", 390, "atlas"], [7545, 7578, 5, "X46", "", "", 391, "wet"], [7578, 7602, 5, "47", "", "", 392, ""], [7602, 7606, 5, "V6", "", "", 392, "flash"], [7606, 7630, 5, "L1", "", "", 393, ""], [7630, 7654, 5, "P1", "", "", 394, "wet"], [7654, 7692, 5, "48", "", "", 395, "atlas"], [7692, 7730, 5, "@Ear", "", "", 396, ""], [7730, 7773, 5, "49", "stamp", "pollen", 397, ""], [7773, 7805, 5, "V4", "", "", 398, ""], [7805, 7844, 5, "50", "note", "We brought back no specimens.", 399, "atlas"], [7844, 7877, 5, "X48", "", "", 400, "wet"], [7877, 7881, 5, "25", "", "", 400, "flash"], [7881, 7919, 5, "51", "", "", 401, "atlas"], [7919, 7948, 5, "P14", "", "", 402, ""], [7948, 7957, 5, "V5", "", "", 403, "wet"], [7957, 7995, 5, "52", "stamp", "lily", 404, ""], [7995, 8030, 5, "P13", "", "", 405, ""], [8030, 8033, 5, "P12", "", "", 405, "flash"], [8033, 8071, 5, "53", "", "", 406, "atlas"], [8071, 8109, 5, "54", "", "", 407, ""], [8109, 8128, 5, "55", "stamp", "halite", 408, "atlas"], [8128, 8161, 5, "XE0", "", "", 409, "wet"], [8161, 8184, 5, "P2", "", "", 410, ""], [8184, 8219, 5, "E1", "", "", 411, ""], [8219, 8260, 5, "L6", "", "", 412, ""], [8260, 8336, 5, "E2", "", "", 413, ""], [8336, 8374, 5, "@Seraph", "", "", 414, "flare"], [8374, 8412, 5, "E4", "", "", 415, ""], [8412, 8488, 5, "E3", "note", "I took off the headphones.", 416, ""], [8488, 8563, 5, "E5", "note", "The mountains kept singing.", 417, ""], [8563, 8639, 5, "L0", "", "", 418, ""], [8639, 8715, 5, "P0", "", "", 419, ""], [8715, 8976, 5, "Z", "end", "Silentroom", 420, ""]];
 var clip=p.importFile(new ImportOptions(File(dir+"Clean.mov")));
 var song=p.importFile(new ImportOptions(File(dir+"../Silentroom - Angel Echo.mp3")));
 var reels=p.items.addFolder("01   /   CHAPTERS");
 var tl=p.items.addComp("ANGEL ECHO    II    /    MASTER",W,H,1,8976/30,30);
 var audio=tl.layers.add(song);audio.name="Silentroom   /   Angel Echo";
 var first=[0,1212,2424,3637,4849,7275,8976];
 var tags=["I.   Sounding","II.   Immersion","III.   Incubation","IV.   The Choir","V.   Rupture","VI.   Afterimage"];
 for(var ch=0;ch<6;ch++){
  var begin=first[ch],end=first[ch+1];
  var co=p.items.addComp(tags[ch],W,H,1,(end-begin)/30,30);co.parentFolder=reels;
  var layer=tl.layers.add(co);trim(layer,begin,end);layer.label=[9,14,3,12,1,8][ch];
  tl.markerProperty.setValueAtTime(begin/30,new MarkerValue(tags[ch]));
  var count=0;
  for(var i=0;i<shots.length;i++){
   var r=shots[i];if(r[2]!==ch)continue;
   var b=r[0]-begin,e=r[1]-begin;
   var l=co.layers.add(clip);
   l.startTime=-begin/30;l.inPoint=b/30;l.outPoint=e/30;l.name=("00"+i).slice(-3)+"    /    "+r[3]+"    "+r[7];
   l.label=r[3].indexOf("@")===0?11:(r[7]==="flash"?1:9);
   if(r[7]!=="flash"){
    var magnify={65:[171,390,489],98:[132,1250,540],136:[125,960,345],281:[205,301,603],333:[194,1721,322],372:[171,875,172],45:[121,957,442],229:[150,792,487],327:[123,841,449],364:[146,1040,348],184:[146,1083,325],76:[135,911,298]}[r[6]];
    if(magnify){
      l.scale.setValue([magnify[0],magnify[0]]);
      l.position.setValue([magnify[1],magnify[2]]);
    }
   }
   count++;
  }
  for(var i=0;i<shots.length;i++){
   var r=shots[i];if(r[2]!==ch)continue;
   var b=r[0]-begin,e=r[1]-begin,mode=r[4],msg=r[5];
   if(mode==="chapter"){mark(co,b,Math.min(e,b+48),ch)}
   if(mode==="title"){mainTitle(co,b,Number(shots[i+2][1])-begin)}
   if(mode==="stamp"){stamp(co,b,Math.min(b+14,e),msg,i)}
   if(mode==="note"){note(co,b,e,msg)}
   if(mode==="end"){endTitle(co,b+4,b+188)}
   if(mode!=="")co.markerProperty.setValueAtTime(b/30,new MarkerValue(msg));
   if(r[7]==="atlas" && mode==="" && e-b>12){
    var dur=Math.min(b+15,e);
    type(co,b,dur,"SER.  "+numerals[ch]+"   /   "+("00"+i).slice(-3),mono,15,250,810,145,dim,17);
    type(co,b,dur,"SALINA     FIELD   UNIT",mono,14,1620,810,165,dim,-17)
   }
   if((r[7]==="flare" || r[7]==="detail") && !mode && i%2===1){
    var size=r[7]==="flare"?495:257;
    var l=shape(co,b,e,960,432,size,size,ivory,1.2,"Aperture");
    scale(l,b,e,67,119);l.opacity.setValue(58);
    for(var side=-1;side<=1;side+=2){
     type(co,b,e,side===1?"+":"+",mono,23,960+side*475,432,0,verm,side*170,0)
    }
   }
  }
  log(tags[ch]+"    "+count+" cuts");
 }
 tl.openInViewer();tl.time=20.7;
 var q=queue(tl,"Composite");p.save(File(dir+"Echo_II.aep"));
 log("MASTER saved. Rendering.");
 p.renderQueue.render();log("Render status "+q.status);p.save()
}

app.beginSuppressDialogs();
try{build(!File(dir+"edit-ready.txt").exists);log("done")}catch(e){log("line "+e.line+"  "+e.toString())}
app.endSuppressDialogs(false);logfile.close();


