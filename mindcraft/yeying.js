import {instructions as personaPrompt} from '../../personality.mjs';
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,rm} from 'node:fs/promises';
import {tmpdir} from 'node:os';
import {join} from 'node:path';

export class YeYingCodex {
    static prefix='yeying';
    constructor(name){this.model_name=name||'codex';}
    async sendRequest(turns,systemMessage){
        const dir=await mkdtemp(join(tmpdir(),'yeying-'));
        const out=join(dir,'reply.txt');
        try {
            let preferences='';
            try{preferences=(await readFile('../lessons.txt','utf8')).slice(0,800)}catch{}
            const prompt=JSON.stringify({instructions:systemMessage,preferences,conversation:turns});
            const instructions=personaPrompt()+'\n';
            await new Promise((resolve,reject)=>{
                const p=spawn(process.env.YEYING_CODEX||'codex.exe',['exec','--ephemeral','--ignore-user-config','--skip-git-repo-check','--sandbox','read-only','--disable','shell_tool','-o',out,'-'],{cwd:dir,windowsHide:true,stdio:['pipe','ignore','ignore'],timeout:100000});
                p.on('error',reject);
                p.stdin.on('error',reject);
                p.on('close',code=>code===0?resolve():reject(Error('Codex exit '+code)));
                p.stdin.end(instructions+prompt);
            });
            return (await readFile(out,'utf8')).trim();
        } finally {await rm(dir,{recursive:true,force:true});}
    }
}
