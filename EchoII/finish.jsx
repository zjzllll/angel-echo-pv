function finish(){
 $.evalFile(File(dir+"cuts.js"));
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
