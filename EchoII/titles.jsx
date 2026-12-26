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
#include "finish.jsx"
app.beginSuppressDialogs();
try{build(!File(dir+"edit-ready.txt").exists);log("done")}catch(e){log("line "+e.line+"  "+e.toString())}
app.endSuppressDialogs(false);logfile.close();


