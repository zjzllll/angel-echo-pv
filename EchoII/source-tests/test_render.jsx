(function(){
var f=File("EchoII/test_render.txt");f.open("w");
app.beginSuppressDialogs();
try{var p=app.project;if(p.file.name=="test.aep"){
var q=p.renderQueue.item(1);var o=q.outputModule(1);f.writeln(o.name);o.applyTemplate("高品质");o=q.outputModule(1);o.file=File("EchoII/ae_test.mov");f.writeln(o.name);f.writeln(o.file.fsName);p.save();p.renderQueue.render();f.writeln(q.status);}}
catch(e){f.writeln(e.toString())}app.endSuppressDialogs(false);f.close()})();
