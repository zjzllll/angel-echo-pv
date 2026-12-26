(function(){
var f=File("EchoII/ae.txt"); f.encoding="UTF-8"; f.open("w");
try {var p=app.project;f.writeln([app.version,p.file,p.numItems,p.dirty]);if(!p.file && !p.numItems && !p.dirty){
var c=p.items.addComp('Proof',1920,864,1,1,30);var l=c.layers.addText('E C H O');l.position.setValue([680,430]);
var q=p.renderQueue.items.add(c);f.writeln(q.templates);f.writeln(q.outputModule(1).templates);q.outputModule(1).file=File('EchoII/test.avi');p.save(File('EchoII/test.aep'));}}
catch(e){f.writeln(e.toString())}f.close()})()
