package night;
import java.lang.reflect.*;
import java.nio.file.*;
import java.util.*;
import net.fabricmc.api.ClientModInitializer;

public class Bridge implements ClientModInitializer {
    static Path dir=Paths.get(System.getProperty("yeying.home", "."),"runtime");
    static final String[] keys={"forward","back","left","right","jump","sneak","sprint","mine"};
    static final int[] ids={1894,1881,1913,1849,1903,1832,1867,1886};
    final Set<String> held=new HashSet<>();
    Object last;
    long end, report;
    String follow="", result="idle", owner="";
    public void onInitializeClient(){
        try {
            if(System.getProperty("yeying.home")==null || !Files.isRegularFile(dir.resolve("account")) ||
                    !Files.isRegularFile(dir.resolve("leader"))){
                System.err.println("YeYing disabled: configure players and set -Dyeying.home");
                return;
            }
            leader=new String(Files.readAllBytes(dir.resolve("leader")),"UTF-8").trim();
            // Stale commands are rejected by timestamp.
            Class<?> events=Class.forName("net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents");
            Class<?> type=Class.forName(events.getName()+"$StartTick");
            Object listener=Proxy.newProxyInstance(type.getClassLoader(),new Class[]{type},(p,m,a)->{
                if(m.getName().equals("onStartTick")){tick(a[0]);return null;}
                if(m.getName().equals("hashCode"))return System.identityHashCode(p);
                if(m.getName().equals("equals"))return p==a[0];
                return "YeYing";
            });
            Class.forName("net.fabricmc.fabric.api.event.Event").getMethod("register",Object.class)
                .invoke(events.getField("START_CLIENT_TICK").get(null),listener);
            Class<?> messages=Class.forName("net.fabricmc.fabric.api.client.message.v1.ClientReceiveMessageEvents");
            Class<?> chat=Class.forName(messages.getName()+"$Chat");
            Object receiver=Proxy.newProxyInstance(chat.getClassLoader(),new Class[]{chat},(p,m,a)->{
                if(m.getName().equals("onReceiveChatMessage")){
                    try{receive(a[1],a[2]);}catch(Exception e){e.printStackTrace();}
                    return null;
                }
                if(m.getName().equals("hashCode"))return System.identityHashCode(p);
                if(m.getName().equals("equals"))return p==a[0];
                return "YeYingChat";
            });
            Class.forName("net.fabricmc.fabric.api.event.Event").getMethod("register",Object.class)
                .invoke(messages.getField("CHAT").get(null),receiver);
        }catch(Exception e){throw new RuntimeException(e);}
    }
    String leader="DemoPlayer";
    String session="";
    Object client;
    boolean local()throws Exception{
        if(client==null||session.isEmpty()||last==null||last!=field(client,1724)||!owner.equals(name(last)))return false;
        Object server=get(client,1558);
        return server!=null&&"127.0.0.1:25576".equals(field(server,3761));
    }
    String token()throws Exception{
        Path key=dir.resolve("chat_key");
        return Files.exists(key)?new String(Files.readAllBytes(key),"UTF-8").trim():"";
    }
    void receive(Object message,Object profile)throws Exception{
        if(profile==null||message==null||!leader.equals(profile.getClass().getMethod("getName").invoke(profile))||!local())return;
        String key=token();
        if(key.isEmpty())return;
        String text=(String)get(message,44862);
        Path dst=dir.resolve("in-"+System.currentTimeMillis()+"-"+UUID.randomUUID()+".chat");
        Path tmp=dir.resolve("chat_in.tmp");
        Files.write(tmp,(session+" "+key+" "+text).getBytes("UTF-8"));
        Files.move(tmp,dst);
    }
    void reply(long now)throws Exception{
        Path out=dir.resolve("chat_out");
        if(!Files.exists(out))return;
        String[] a=new String(Files.readAllBytes(out),"UTF-8").split(" ",4);
        Files.delete(out);
        if(a.length!=4||!local()||!session.equals(a[0])||a[1].isEmpty()||!a[1].equals(token())
            ||Math.abs(now-Long.parseLong(a[2]))>5000)return;
        String text=a[3].trim();
        if(text.isEmpty()||text.length()>240||text.startsWith("/")||text.matches("(?s).*[\\p{Cntrl}§].*"))return;
        Object net=get(client,1562);
        net.getClass().getMethod("method_45729",String.class).invoke(net,text);
        Files.write(dir.resolve("chat_ack"),a[2].getBytes("UTF-8"));
    }
    static Object field(Object o,int n)throws Exception{return o.getClass().getField("field_"+n).get(o);}
    static Object get(Object o,int n)throws Exception{return o.getClass().getMethod("method_"+n).invoke(o);}
    static String name(Object p)throws Exception{
        Object profile=get(p,7334);
        return (String)profile.getClass().getMethod("getName").invoke(profile);
    }
    static double pos(Object p,int i)throws Exception{return (double)get(p,i);}
    static String describe(Object p)throws Exception{
        return String.format(Locale.ROOT,"%s %.2f %.2f %.2f",name(p),pos(p,23317),pos(p,23318),pos(p,23321));
    }
    static void look(Object p,float yaw,float pitch)throws Exception{
        if(!Float.isFinite(yaw)||!(Math.abs(pitch)<=90))throw new IllegalArgumentException();
        p.getClass().getMethod("method_36456",float.class).invoke(p,yaw);
        p.getClass().getMethod("method_36457",float.class).invoke(p,pitch);
    }
    void press(Object opts,String k,boolean down)throws Exception{
        Object key=field(opts,ids[Arrays.asList(keys).indexOf(k)]);
        key.getClass().getMethod("method_23481",boolean.class).invoke(key,down);
        if(down)held.add(k);else held.remove(k);
    }
    // Ported from PrismarineJS/mineflayer lib/plugins/physics.js (MIT,
    // see Mineflayer-LICENSE.txt). Degrees per Minecraft tick, with easing.
    static float deltaYaw(float target,float yaw){
        float d=(target-yaw)%360f;
        if(d < -180)d+=360;
        else if(d > 180)d-=360;
        return d;
    }
    static float limit(float x,float cap){return Math.max(-cap,Math.min(cap,x));}
    float turnSpeed,targetYaw,targetPitch;
    boolean steering,walking;
    float turn(Object p,float target,float pitch)throws Exception{
        float yaw=(float)get(p,36454),oldPitch=(float)get(p,36455);
        float d=deltaYaw(target,yaw);
        if(Math.abs(d)>170 && turnSpeed*d<0)d-=Math.copySign(360f,d);
        turnSpeed+=limit(limit(.24f*d,6.5f)-turnSpeed,1.25f);
        if(Math.abs(d)<Math.abs(turnSpeed))turnSpeed=d;
        if(Math.abs(d)<.15f)turnSpeed=0;
        look(p,yaw+turnSpeed,oldPitch+limit((pitch-oldPitch)*.23f,3f));
        return Math.abs(d-turnSpeed);
    }
    boolean clearAhead(Object world,Object p)throws Exception{
        if(!world.getClass().getName().startsWith("net.minecraft."))return true;
        Class<?> bp=Class.forName("net.minecraft.class_2338");
        Constructor<?> ctor=bp.getConstructor(int.class,int.class,int.class);
        Method read=world.getClass().getMethod("method_8320",bp);
        double a=Math.toRadians((float)get(p,36454));
        int y=(int)Math.floor(pos(p,23318));
        for(double t:new double[]{.36,.76})for(double side:new double[]{-.31,.31}){
            int x=(int)Math.floor(pos(p,23317)-Math.sin(a)*t+Math.cos(a)*side);
            int z=(int)Math.floor(pos(p,23321)+Math.cos(a)*t+Math.sin(a)*side);
            if(!safe.contains(block(world,read,ctor,x,y-1,z))||!air(block(world,read,ctor,x,y,z))||!air(block(world,read,ctor,x,y+1,z)))return false;
        }
        return true;
    }
    void stop(Object opts)throws Exception{
        for(String k:new HashSet<>(held))press(opts,k,false);
        prey="";wood="";follow="";end=0;steering=false;walking=false;turnSpeed=0;
    }
    static void status(String s)throws Exception{
        Path tmp=dir.resolve("status.tmp");
        Files.write(tmp,s.getBytes("UTF-8"));
        Files.move(tmp,dir.resolve("status"),StandardCopyOption.REPLACE_EXISTING);
    }
    static String block(Object w,Method read,Constructor<?> ctor,int x,int y,int z)throws Exception{
        String state=read.invoke(w,ctor.newInstance(x,y,z)).toString();
        int end=state.indexOf('}');
        return state.startsWith("Block{minecraft:")&&end>16?state.substring(16,end):"?";
    }
    static final Set<String> safe=new HashSet<>(Arrays.asList(
        "grass_block","dirt","stone","cobblestone","sand","gravel","granite","andesite","diorite",
        "oak_planks","spruce_planks","birch_planks","stone_bricks","deepslate","bedrock","bricks"));
    static boolean air(String b){return b.equals("air")||b.equals("cave_air")||b.equals("short_grass");}
    // One ticket authorizes only the selected upright trunk, never adjacent blocks.
    String prey="";
    static boolean cow(Object q)throws Exception{
        return q!=null&&q.getClass().getName().equals("net.minecraft.class_1430")
            &&!(boolean)get(q,6109)&&!(boolean)get(q,16914);
    }
    void strike(Object mc,Object p)throws Exception{
        Object hit=field(mc,1765);
        if(hit==null||!hit.getClass().getName().equals("net.minecraft.class_3966"))return;
        Object q=get(hit,17782);
        if(!cow(q)||!prey.equals(get(q,5667).toString())||(float)get(q,6032)<=0)return;
        if(!local()||token().isEmpty()||!(boolean)get(p,24828)||(float)get(p,6032)<16
            ||(int)get(get(p,7344),7586)<7||!"hunt".equals(new String(Files.readAllBytes(dir.resolve("mode")),"UTF-8").trim()))return;
        if((float)p.getClass().getMethod("method_7261",float.class).invoke(p,0.0f)<.99f)return;
        // Avoid collateral sword sweep around other living entities.
        Class<?> living=Class.forName("net.minecraft.class_1309");
        for(Object other:(Iterable<?>)get(field(mc,1687),18112)){
            if(other==q||other==p||!living.isInstance(other))continue;
            if(Math.abs(pos(other,23318)-pos(q,23318))<2.5 &&
                Math.hypot(pos(other,23317)-pos(q,23317),pos(other,23321)-pos(q,23321))<2.6)return;
        }
        Method action=mc.getClass().getDeclaredMethod("method_1536");
        action.setAccessible(true);action.invoke(mc);
    }
    String wood="";
    int tx,ty,tz;
    static final Set<String> logs=new HashSet<>(Arrays.asList("oak_log","birch_log","spruce_log","cherry_log","acacia_log","jungle_log"));
    static boolean trunk(String s){return logs.contains(s);}
    static String hit(Object mc)throws Exception{
        Object target=field(mc,1765);
        if(target==null||!get(target,17783).toString().equals("BLOCK"))return "-";
        Object at=get(target,17777);
        return get(at,10263)+","+get(at,10264)+","+get(at,10260);
    }
    boolean lockedOn(Object mc,Object world,Object p)throws Exception{
        if(wood.isEmpty()||!trunk(wood)||!(tx+","+ty+","+tz).equals(hit(mc)))return false;
        if(!"127.0.0.1:25576".equals(field(get(mc,1558),3761))||!(boolean)get(p,24828)||(float)get(p,6032)<16)return false;
        if(!"wood".equals(new String(Files.readAllBytes(dir.resolve("mode")),"UTF-8").trim()))return false;
        double dx=tx+.5-pos(p,23317),dy=ty+.5-pos(p,23320),dz=tz+.5-pos(p,23321);
        if(dx*dx+dy*dy+dz*dz>17)return false;
        Class<?> bp=Class.forName("net.minecraft.class_2338");
        return wood.equals(block(world,world.getClass().getMethod("method_8320",bp),bp.getConstructor(int.class,int.class,int.class),tx,ty,tz));
    }
    static String forest(Object mc,Object p,Object world,Method read,Constructor<?> ctor,int x,int y,int z)throws Exception{
        StringBuilder out=new StringBuilder();
        // Each column includes remaining logs after the bottom two have been removed.
        for(int j=z-4;j<=z+4;j++)for(int i=x-4;i<=x+4;i++){
            String kind="";
            int mask=0;
            for(int k=0;k<=5;k++){
                String b=block(world,read,ctor,i,y+k,j);
                if(!trunk(b))continue;
                if(kind.isEmpty())kind=b;
                if(b.equals(kind))mask|=1<<k;
            }
            if(mask==0)continue;
            int h=32-Integer.numberOfLeadingZeros(mask);
            boolean rooted=Arrays.asList("grass_block","dirt","podzol","coarse_dirt").contains(block(world,read,ctor,i,y-1,j));
            boolean tree=rooted&&h>=3&&h<=5&&mask==(1<<h)-1;
            String leaf=kind.replace("_log","_leaves");
            int leaves=0;
            if(tree){
                for(int[] o:new int[][]{{0,0},{1,0},{-1,0},{0,1},{0,-1}}){
                    Object state=read.invoke(world,ctor.newInstance(i+o[0],y+h,j+o[1]));
                    String value=state.toString();
                    if(value.startsWith("Block{minecraft:"+leaf+"}")&&value.contains("persistent=false"))leaves++;
                }
                for(int k=0;k<h;k++){
                    String state=read.invoke(world,ctor.newInstance(i,y+k,j)).toString();
                    if(!state.contains("axis=y"))tree=false;
                }
            }
            out.append(i+","+y+","+j+","+kind+","+mask+","+(tree&&leaves>=2?1:0)+";");
        }
        return "\ntrees "+out+"\naim "+hit(mc)+" "+get(p,23320)+" "+get(field(mc,1729),1613);
    }
    static String sense(Object mc,Object world,Object p)throws Exception{
        Object server=get(mc,1558);
        String address=server==null?"singleplayer":String.valueOf(field(server,3761));
        StringBuilder grid=new StringBuilder();
        Class<?> bp=Class.forName("net.minecraft.class_2338");
        Constructor<?> ctor=bp.getConstructor(int.class,int.class,int.class);
        Method read=world.getClass().getMethod("method_8320",bp);
        int x=(int)Math.floor(pos(p,23317)),y=(int)Math.floor(pos(p,23318)),z=(int)Math.floor(pos(p,23321));
        for(int j=z-4;j<=z+4;j++)for(int i=x-4;i<=x+4;i++){
            String floor=block(world,read,ctor,i,y-1,j);
            grid.append(safe.contains(floor)&&air(block(world,read,ctor,i,y,j))&&air(block(world,read,ctor,i,y+1,j))?'.':'#');
        }
        StringBuilder items=new StringBuilder(); int logCount=0;
        Object inv=get(p,31548);
        Method stack=inv.getClass().getMethod("method_5438",int.class);
        for(int i=0;i<36;i++){
            Object item=stack.invoke(inv,i);
            if((int)get(item,7947)>0&&trunk(get(item,7909).toString().replace("minecraft:","")))logCount+=(int)get(item,7947);
            if((int)get(item,7947)>0)items.append(i).append(':').append(item).append(';');
        }
        StringBuilder mobs=new StringBuilder(),cows=new StringBuilder();
        Class<?> living=Class.forName("net.minecraft.class_1309");
        int count=0;
        for(Object q:(Iterable<?>)get(world,18112)){
            if(q==p||!living.isInstance(q)||Math.hypot(pos(q,23317)-x,pos(q,23321)-z)>12)continue;
            if(cow(q))cows.append(get(q,5667)).append(",").append(pos(q,23317)).append(",").append(pos(q,23318)).append(",").append(pos(q,23321)).append(",").append(get(q,6032)).append(";");
            mobs.append(get(q,5864)).append('@').append((int)Math.floor(pos(q,23317))).append(',').append((int)Math.floor(pos(q,23321))).append(';');
            if(++count==24)break;
        }
        return " server="+address+" ground="+get(p,24828)+" food="+get(get(p,7344),7586)+" grid="+grid+" wood="+logCount
            +"\ncows "+cows+"\nitems "+items+"\nnear "+mobs+(Files.exists(dir.resolve("mode"))&&"wood".equals(new String(Files.readAllBytes(dir.resolve("mode")),"UTF-8").trim())?forest(mc,p,world,read,ctor,x,y,z):"");
    }
    void tick(Object mc){
        Object opts=null;
        try{
            long now=System.currentTimeMillis();
            opts=field(mc,1690);
            Object p=field(mc,1724),world=field(mc,1687);
            boolean changed=p!=last;
            if(changed){stop(opts);last=p;session="";client=null;}
            Path file=dir.resolve("command");
            boolean pending=Files.exists(file);
            if(!changed&&!pending&&end==0&&now<report)return;
            if(now>=report||changed||pending){
                Path account=dir.resolve("account");
                owner=Files.exists(account)?new String(Files.readAllBytes(account),"UTF-8").trim():"";
            }
            Object profile=get(mc,53462);
            if(!owner.equals(profile.getClass().getMethod("getName").invoke(profile)) ||
                    (p!=null && !owner.equals(name(p)))){
                stop(opts);
                report=now+500;
                return;
            }
            String reason=p==null||world==null?"offline":
                field(mc,1755)!=null?"menu":(float)get(p,6032)<=0?"dead":"";
            if(!reason.isEmpty()||changed){
                stop(opts);Files.deleteIfExists(file);
                if(!reason.isEmpty()){status(reason);report=now+500;return;}
                pending=false;
            }
            if(session.isEmpty()){session=UUID.randomUUID().toString();client=mc;}
            try{reply(now);}catch(Exception e){e.printStackTrace();}
            if(end!=0&&now>=end){stop(opts);result="expired";}
            List<?> players=(List<?>)get(world,18456);
            if(pending){
                String[] a=new String(Files.readAllBytes(file),"UTF-8").trim().split("\\s+");
                Files.delete(file);
                boolean drive=a[1].equals("hunt")||a[1].equals("steer")||a[1].equals("chop");
                if(!drive||!steering)stop(opts);
                result="rejected";
                if(Math.abs(now-Long.parseLong(a[0]))<(drive?350:3000)){
                    result=a[1];
                    switch(a[1]){
                        case "hunt":case "chop":
                        case "steer":
                            prey=a[1].equals("hunt")?a[5]:"";wood="";
                            if(a[1].equals("chop")){
                                tx=Integer.parseInt(a[5]);ty=Integer.parseInt(a[6]);tz=Integer.parseInt(a[7]);wood=a[8];
                            }
                            targetYaw=Float.parseFloat(a[2]);
                            targetPitch=Float.parseFloat(a[3]);
                            walking=a[4].equals("1");
                            steering=true;
                            end=now+400;
                            break;
                        case "stop":break;
                        case "look":look(p,Float.parseFloat(a[2]),Float.parseFloat(a[3]));break;
                        case "slot":
                            int slot=Integer.parseInt(a[2])-1;
                            if(slot<0||slot>8)throw new IllegalArgumentException();
                            Object inv=get(p,31548);inv.getClass().getField("field_7545").setInt(inv,slot);break;
                        case "attack":case "use":
                            Method action=mc.getClass().getDeclaredMethod(a[1].equals("attack")?"method_1536":"method_1583");
                            action.setAccessible(true);action.invoke(mc);break;
                        case "move":case "follow":
                            int ms=Integer.parseInt(a[2]);
                            if(ms<1||ms>(a[1].equals("move")?10000:60000))throw new IllegalArgumentException();
                            end=now+ms;
                            if(a[1].equals("follow"))follow=a[3];
                            else for(int i=3;i<a.length;i++)press(opts,a[i],true);
                            break;
                        default:throw new IllegalArgumentException();
                    }
                }
            }
            if(steering){
                if((boolean)get(mc,1569)){stop(opts);result="manual";}
                else{
                    float error=turn(p,targetYaw,targetPitch);
                    if(!prey.isEmpty()&&!walking&&error<5)strike(mc,p);
                    boolean go=walking && error<(held.contains("forward")?36:19) && clearAhead(world,p);
                    boolean cut=!walking && !wood.isEmpty() && error<1 && Math.abs(targetPitch-(float)get(p,36455))<1 && lockedOn(mc,world,p);
                    if(cut!=held.contains("mine"))press(opts,"mine",cut);
                    if(go!=held.contains("forward"))press(opts,"forward",go);
                }
            }
            if(!follow.isEmpty()){
                Object target=null;
                for(Object q:players)if(q!=p&&name(q).equals(follow))target=q;
                if(target==null){stop(opts);result="target lost";}
                else{
                    double x=pos(target,23317)-pos(p,23317),z=pos(target,23321)-pos(p,23321);
                    float angle=turn(p,(float)Math.toDegrees(Math.atan2(-x,z)),0);
                    press(opts,"forward",angle<25&&Math.hypot(x,z)>3);
                    press(opts,"jump",Math.hypot(x,z)>3&&pos(target,23318)>pos(p,23318)+0.5);
                }
            }
            for(String k:held)press(opts,k,true);
            if(now>=report||pending||changed){
                report=now+300;
                String s=describe(p)+" yaw="+get(p,36454)+" pitch="+get(p,36455)+" hp="+get(p,6032)
                    +" motion=3 focused="+get(mc,1569)+" chat="+session+" action="+result+" "+held+" "+follow;
                if(mc.getClass().getName().startsWith("net.minecraft.")){
                    try{s+=sense(mc,world,p);}
                    catch(Exception e){s+=" grid=error\nsenseError "+e;}
                }
                for(Object q:players)if(q!=p)s+="\n"+describe(q);
                status(s);
            }
        }catch(Exception e){
            try{stop(opts);status("error "+e);}catch(Exception ignored){}
            report=System.currentTimeMillis()+1000;
        }
    }
}
