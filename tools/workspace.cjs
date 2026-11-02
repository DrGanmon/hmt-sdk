'use strict';
// Workspace folders for Node tests (same rules as tools/common.py): local/ of the hack-my-tizen workspace for
// temporary test data, or the system temp folder when the repository is used outside a workspace.
var fs=require('fs'),path=require('path'),os=require('os');
var dir=path.resolve(__dirname,'..');while(dir!==path.dirname(dir)&&!fs.existsSync(path.join(dir,'.hmt-workspace')))dir=path.dirname(dir);
var workspace=fs.existsSync(path.join(dir,'.hmt-workspace'))?dir:null;
var local=workspace?path.join(workspace,'local'):os.tmpdir();fs.mkdirSync(local,{recursive:true,mode:0o700});
module.exports={workspace:workspace,local:local};
