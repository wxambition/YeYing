import {role} from './personality.mjs';
import './src/utils/project_dir.js';
import * as mc from './src/mindcraft/mindcraft.js';
import settings from './settings.js';
import {readFileSync} from 'node:fs';
const read=n=>readFileSync('../'+n,'utf8').trim();
const id=process.env.YEYING_SESSION;
if(!id||read('mf_session')!==id)throw Error('Launch through control.cmd');
process.env.YEYING_BOT=read('account');
process.env.YEYING_LEADER=read('leader');
Object.assign(settings,{host:'127.0.0.1',port:25576,minecraft_version:'1.21.4',auth:'offline',
    mindserver_port:18476,only_chat_with:[read('leader')],allow_insecure_coding:false,
    allow_vision:false,init_message:null,show_command_syntax:'none',max_commands:8,
    blocked_actions:['!newAction','!restart','!messageBot'],language:'en',load_memory:true,
    profile:{name:read('account'),model:{api:'yeying',model:'codex'},modes:{...role.modes,cheat:false}}});
await mc.init(false,18476);
let closing=false;
setInterval(()=>{
    let live=false;
    try{ live=read('mf_session')===id }catch{}
    if(!live&&!closing){closing=true;mc.shutdown()}
},200);
await mc.createAgent(settings);
