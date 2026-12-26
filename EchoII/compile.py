from pathlib import Path
js=Path('titles.jsx').read_text('utf-8-sig');fin=Path('finish.jsx').read_text('utf-8-sig')
fin=fin.replace('$.evalFile(File(dir+"cuts.js"));',Path('cuts.js').read_text('utf8'))
fin=fin.replace('count++;','''if(r[7]!=="flash"){
    var magnify={65:[171,390,489],98:[132,1250,540],136:[113,960,345],281:[205,301,603],333:[168,1721,322],372:[136,875,172],45:[121,957,442],229:[150,792,487],327:[123,841,449],364:[146,1040,348],184:[146,1083,325],76:[135,911,298]}[r[6]];
    if(magnify){
      l.scale.setValue([magnify[0],magnify[0]]);
      l.position.setValue([magnify[1],magnify[2]]);
    }
   }
   count++;''').replace('136,875,172','171,875,172').replace('113,960,345','125,960,345').replace('168,1721,322','194,1721,322')
Path('composite.jsx').write_text(js.replace('#include "finish.jsx"',fin),'utf-8-sig')
