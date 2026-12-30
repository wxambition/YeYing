import test from 'node:test';
import assert from 'node:assert/strict';
import {role, companion, instructions} from './runtime/mindcraft-ref/personality.mjs';
process.env.YEYING_LEADER='Player';
process.env.YEYING_BOT='Tiger';
function fixture(person=role){
    const messages=[],moves=[];
    let now=0;
    const bot={players:{Player:{entity:{position:{distanceTo:()=>4}}}},health:20,food:20,entity:{onGround:true},
        inventory:{items:()=>[]},pathfinder:{isMoving:()=>false},getControlState:()=>false,setControlState:(k,v)=>moves.push([k,v])};
    const social=companion({bot,isIdle:()=>true,openChat:m=>messages.push(m)},person,()=>now);
    return {bot,messages,moves,...social,advance:t=>now+=t};
}
test('food offers use observed stacks only',()=>{
    const a=fixture();
    assert.equal(a.respond('我饿了'),false);
    a.bot.inventory.items=()=>[{name:'bread',count:3}];
    assert.equal(a.respond('夜影，我饿了。'),true);
    assert.match(a.messages[0],/3个面包/);
    assert.equal(a.respond('我饿了，去做饭'),false);
});
test('reunion requires prior encounter and absence, cooldown suppresses spam',()=>{
    const a=fixture();
    a.presence(100);a.advance(100000);a.presence(3);
    assert.equal(a.messages.length,0);
    for(let i=0;i<2;i++){a.presence(30);a.advance(95000);a.presence(4)}
    assert.equal(a.messages.length,1);
});
test('yield on direct request, not on quoted speech',()=>{
    const a=fixture();
    assert.equal(a.respond('夜影，我自己来！'),'stop');
    assert.equal(a.respond('他说我自己来'),false);
});
test('acknowledge once, release sneak, avoid combat interruption',async()=>{
    const a=fixture();
    a.bot.in_combat=true;a.respond('谢谢');assert.equal(a.moves.length,0);
    a.bot.in_combat=false;a.respond('谢谢');a.respond('谢谢');
    assert.equal(a.messages.length,1);
    await new Promise(r=>setTimeout(r,300));
    assert.deepEqual(a.moves,[['sneak',true],['sneak',false]]);
});
test('another profile changes behavior and wording independently',()=>{
    const b=structuredClone(role);
    b.identity='测试角色';b.social.thanks=['收到'];b.social.acknowledgeWithSneak=false;
    const a=fixture(b);a.respond('谢谢');
    assert.deepEqual(a.messages,['收到']);assert.equal(a.moves.length,0);
    assert.match(instructions(b),/^测试角色/);assert.match(instructions(),/夜影/);
});
