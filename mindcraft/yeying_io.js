import {companion} from './personality.mjs';
import fs from 'node:fs';
import path from 'node:path';
const run=process.env.YEYING_SESSION;
const file=n=>path.resolve('..','mf_'+n);
const read=n=>{try{return fs.readFileSync(file(n),'utf8').trim()}catch{return ''}};
function write(n,s){
    try{const tmp=file(n)+'.'+process.pid+'.tmp';fs.writeFileSync(tmp,s);fs.renameSync(tmp,file(n))}catch{}
}
export function attach(agent,respond){
    const leader=process.env.YEYING_LEADER;
    const bot=agent.bot;
    const social=companion(agent);
    agent.yyRespond=social.respond;
    agent.yySpeak=text=>{
        if(read('voice_on')===run)write('voice_reply',run+' '+run+' '+text.slice(0,160));
    };
    const tick=setInterval(()=>{
        if(read('session')!==run){clearInterval(tick);return}
        const nearby=bot.players[leader]?.entity;
        if(bot.entity && !agent.shut_up) social.presence(nearby?nearby.position.distanceTo(bot.entity.position):Infinity);
        write('status',run+' '+JSON.stringify({hp:bot.health,food:bot.food,owner:!!bot.players[leader]?.entity,task:agent.actions.currentActionLabel||'idle'}));
        const msg=read('input');
        if(msg.startsWith(run+' ')){
            try{fs.unlinkSync(file('input'))}catch{return}
            const text=msg.slice(run.length+1);
            if(text && !text.startsWith('!')){
                agent.yyPrivateUntil=Date.now()+120000;
                respond(leader,text,true);
            }
        }
    },300);
    bot.once('end',()=>clearInterval(tick));
}
