package night;
import java.nio.file.*;
public class ChatTest {
    public ChatTest field_1724=this;
    public String field_3761="127.0.0.1:25576", sent="", user="DemoBot";
    public ChatTest method_1558(){return this;}
    public ChatTest method_7334(){return this;}
    public String getName(){return user;}
    public String method_44862(){return "鏉ユ垜杩欏効";}
    public ChatTest method_1562(){return this;}
    public void method_45729(String s){sent=s;}
    public static void main(String[] args)throws Exception {
        Bridge b=new Bridge();
        ChatTest t=new ChatTest(), sender=new ChatTest();
        b.owner=t.user;b.client=t;b.last=t;b.session="abc";
        Path dir=Bridge.dir=Files.createTempDirectory("yy-chat");
        Files.write(dir.resolve("chat_key"),"test".getBytes());
        b.receive(sender,sender);
        assert dir.toFile().list().length==1;
        sender.user="DemoPlayer";
        b.receive(sender,sender);
        assert dir.toFile().list().length==2;
        for(String msg:new String[]{"abc test 10000 /op bad","abc old 10000 no","old test 10000 no","abc test 1000 no","abc test 10000 hi\nhi"}){
            Files.write(dir.resolve("chat_out"),msg.getBytes("UTF-8"));b.reply(10000);assert t.sent.isEmpty();
        }
        Files.write(dir.resolve("chat_out"),"abc test 10000 濂藉晩".getBytes("UTF-8"));
        b.reply(10000);assert t.sent.equals("濂藉晩");
        t.field_3761="example.com";
        Files.write(dir.resolve("chat_out"),"abc test 10000 no".getBytes());b.reply(10000);assert t.sent.equals("濂藉晩");
        System.out.println("PASS chat identity, isolation, expiry, command rejection and transport");
    }
}
