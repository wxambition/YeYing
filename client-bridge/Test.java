package night;
import java.nio.file.*;
import java.util.*;
public class Test {
 public Test field_1690=this, field_1724=this, field_1687=this, field_1755=null, field_1894=this;
 boolean down;
 public void method_23481(boolean b){if(down&&!b)releases++;down=b;}
 public Test method_53462(){return this;}
 public Test method_7334(){return this;}
 public String getName(){return "TestBot";}
 public float method_6032(){return 20;}
 public boolean method_1569(){return false;}
 public double method_23317(){return 0;}
 public double method_23318(){return 1;}
 public double method_23321(){return 2;}
 float yaw; int releases;
 public void method_36456(float y){yaw=y;}
 public void method_36457(float pitch){}
 public float method_36454(){return yaw;}
 public float method_36455(){return 0;}
 public List<Test> method_18456(){return Collections.emptyList();}
 public static void main(String[] args)throws Exception{
    Bridge b=new Bridge(); Test t=new Test();
    Bridge.dir=Files.createTempDirectory("yeying-test");
    Path a=Bridge.dir.resolve("account"), c=Bridge.dir.resolve("command");
    b.tick(t);
    Files.write(c,(System.currentTimeMillis()+" move 500 forward").getBytes());b.tick(t);assert !t.down && Files.exists(c) && !Files.exists(Bridge.dir.resolve("status"));
    Files.write(a,"TestBot".getBytes());
    Files.write(c,(System.currentTimeMillis()+" move 500 forward").getBytes());b.tick(t);assert t.down;
    b.end=1;b.tick(t);assert !t.down;
    Files.write(c,(System.currentTimeMillis()+" move 500 forward").getBytes());b.tick(t);assert t.down;
    t.field_1755=t;b.tick(t);assert !t.down;
    t.field_1755=null;t.yaw=179;
    assert Bridge.deltaYaw(-179,179)==2;
    for(int i=0;i<45;i++){
        float old=t.yaw;
        Files.write(c,(System.currentTimeMillis()+" steer -91 0 1").getBytes());b.tick(t);
        assert Math.abs(t.yaw-old)<=6.501;
        if(i==0)assert !t.down;
    }
    assert t.down && Math.abs(t.yaw-269)<.2;
    int count=t.releases;
    for(int i=0;i<20;i++){
        Files.write(c,(System.currentTimeMillis()+" steer -89 0 1").getBytes());b.tick(t);
        assert t.down && count==t.releases;
    }
    b.end=1;b.tick(t);assert !t.down;
    System.out.println("PASS smooth turn, wrap, continuous walking and watchdog");
    System.out.println("PASS account, background move, timeout, menu");
 }
}
