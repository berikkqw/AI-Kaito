// Standalone fail-open bridge. Built with Windows' .NET Framework compiler, no Visual Studio.
using System;
using System.Collections.Generic;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

class Relay {
    [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)]
    struct Credential {
        public UInt32 Flags, Type;
        public string TargetName, Comment;
        public System.Runtime.InteropServices.ComTypes.FILETIME LastWritten;
        public UInt32 BlobSize;
        public IntPtr Blob;
        public UInt32 Persist, AttributeCount;
        public IntPtr Attributes;
        public string TargetAlias, UserName;
    }
    [DllImport("advapi32.dll",EntryPoint="CredReadW",CharSet=CharSet.Unicode,SetLastError=true)]
    static extern bool CredRead(string target,UInt32 type,UInt32 flags,out IntPtr value);
    [DllImport("advapi32.dll")] static extern void CredFree(IntPtr value);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern UInt32 GetWindowThreadProcessId(IntPtr window,out UInt32 pid);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr window,StringBuilder text,int count);
    static string token;
    static int port;
    // Responses come only from the authenticated local server. Read just its envelope
    // keys; decision JSON is forwarded byte-for-byte, never interpreted as a command.
    static string Field(string json,string key) {
        int start=-1,depth=0;
        for(int index=0;index<json.Length;index++) {
            char current=json[index];
            if(current=='{'||current=='[')depth++;
            else if(current=='}'||current==']')depth--;
            else if(current=='"') {
                int quote=index++;
                while(index<json.Length) { if(json[index]=='\\')index+=2;else if(json[index]=='"')break;else index++; }
                if(depth==1&&index<json.Length&&json.Substring(quote+1,index-quote-1)==key) {
                    int colon=index+1;while(colon<json.Length&&Char.IsWhiteSpace(json[colon]))colon++;
                    if(colon<json.Length&&json[colon]==':') { start=quote;break; }
                }
            }
        }
        if(start<0)return null;start=json.IndexOf(':',start)+1;
        while(start<json.Length&&Char.IsWhiteSpace(json[start]))start++;
        if(start>=json.Length)return null;
        if(json[start]=='"') { int end=json.IndexOf('"',start+1);return end>start?json.Substring(start+1,end-start-1):null; }
        int stop=start;while(stop<json.Length&&json[stop]!=','&&json[stop]!='}')stop++;
        return json.Substring(start,stop-start).Trim();
    }
    static string Quote(string value) {
        StringBuilder escaped=new StringBuilder("\"");
        foreach(char c in value) {
            if(c=='"'||c=='\\')escaped.Append('\\').Append(c);
            else if(c<32)escaped.Append("\\u").Append(((int)c).ToString("x4"));
            else escaped.Append(c);
        }
        return escaped.Append('"').ToString();
    }
    static string Secret() {
        IntPtr pointer;
        if(!CredRead("DoAI.Island.Relay.v1",1,0,out pointer))return null;
        try {
            Credential item=(Credential)Marshal.PtrToStructure(pointer,typeof(Credential));
            if(item.BlobSize>4096)return null;
            return Marshal.PtrToStringUni(item.Blob,(int)item.BlobSize/2);
        } finally { CredFree(pointer); }
    }
    static string Request(string method,string path,string body=null) {
        using(TcpClient client=new TcpClient()) {
            IAsyncResult pending=client.BeginConnect(IPAddress.Loopback,port,null,null);
            using(pending.AsyncWaitHandle) { if(!pending.AsyncWaitHandle.WaitOne(60))throw new IOException(); }
            client.EndConnect(pending);client.ReceiveTimeout=100;client.SendTimeout=100;client.NoDelay=true;
            byte[] bytes=Encoding.UTF8.GetBytes(body??"");
            if(bytes.Length>2097152)throw new InvalidDataException();
            if(token.IndexOfAny(new char[]{'\r','\n'})>=0)throw new InvalidDataException();
            byte[] header=Encoding.ASCII.GetBytes(method+" "+path+" HTTP/1.1\r\nHost: 127.0.0.1\r\nConnection: close\r\nAuthorization: Bearer "+token+"\r\nContent-Type: application/json\r\nContent-Length: "+bytes.Length+"\r\n\r\n");
            using(NetworkStream stream=client.GetStream()) {
                stream.Write(header,0,header.Length);if(bytes.Length>0)stream.Write(bytes,0,bytes.Length);
                StringBuilder response=new StringBuilder();
                while(response.Length<8192&&!response.ToString().EndsWith("\r\n\r\n")) { int next=stream.ReadByte();if(next<0)throw new IOException();response.Append((char)next); }
                string[] lines=response.ToString().Split(new string[]{"\r\n"},StringSplitOptions.None);
                if(!lines[0].Contains(" 200 "))return "{}";
                int length=-1;
                foreach(string line in lines)if(line.StartsWith("Content-Length:",StringComparison.OrdinalIgnoreCase))Int32.TryParse(line.Substring(15).Trim(),out length);
                if(length<0||length>1048576)throw new InvalidDataException();
                byte[] output=new byte[length];int offset=0;
                while(offset<length) { int count=stream.Read(output,offset,length-offset);if(count==0)throw new IOException();offset+=count; }
                return Encoding.UTF8.GetString(output);
            }
        }
    }
    static int Main(string[] args) {
        try {
            string directory=Environment.GetEnvironmentVariable("DOAI_DATA_DIR")??Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.ApplicationData),"DoAI");
            string file=Path.Combine(directory,"relay.json");
            if(!File.Exists(file)||new FileInfo(file).Length>4096)return 0;
            string runtime=File.ReadAllText(file);int position=runtime.IndexOf("\"port\"",StringComparison.Ordinal);
            if(position<0)return 0;
            position=runtime.IndexOf(':',position)+1;int end=position;
            while(end<runtime.Length&&runtime[end]!=','&&runtime[end]!='}')end++;
            if(!Int32.TryParse(runtime.Substring(position,end-position).Trim(),out port)||port<1||port>65535)return 0;
            using(TcpClient probe=new TcpClient()) {
                IAsyncResult pending=probe.BeginConnect(IPAddress.Loopback,port,null,null);
                using(pending.AsyncWaitHandle) { if(!pending.AsyncWaitHandle.WaitOne(25))return 0; }
                probe.EndConnect(pending);
            }
            Run(args);
        } catch { }
        return 0;
    }
    static int Run(string[] args) {
        try {
            token=Secret();if(String.IsNullOrEmpty(token))return 0;
            Console.OutputEncoding=new UTF8Encoding(false);
            // Claude pipes UTF-8, irrespective of the Windows OEM console codepage.
            var input=new StreamReader(Console.OpenStandardInput(),new UTF8Encoding(false,true),true);
            char[] chars=new char[2097153];int count=input.ReadBlock(chars,0,chars.Length);
            if(count>2097152)return 0;
            string data=new string(chars,0,count).TrimStart('\uFEFF').Trim();
            if(!data.StartsWith("{")||!data.EndsWith("}"))return 0;
            IntPtr handle=GetForegroundWindow();UInt32 pid;GetWindowThreadProcessId(handle,out pid);
            StringBuilder title=new StringBuilder(1024);GetWindowText(handle,title,1024);
            bool status=Array.IndexOf(args,"--statusline")>=0;
            string extra="\"terminal\":{\"window_id\":"+Quote(handle.ToInt64()+":"+pid)+",\"title\":"+Quote(title.ToString())+"}";
            if(status)extra+=",\"hook_event_name\":\"StatusLine\"";
            data=data.Substring(0,data.Length-1)+(data.Substring(1,data.Length-2).Trim().Length>0?",":"")+extra+"}";
            string result=Request("POST","/event",data);
            int timeout;if(!Int32.TryParse(Field(result,"timeout"),out timeout))timeout=60;
            DateTime deadline=DateTime.UtcNow.AddSeconds(Math.Max(1,Math.Min(60,timeout)));
            while(Field(result,"pending")!=null&&DateTime.UtcNow<deadline) {
                string id=Field(result,"pending");Guid parsed;if(!Guid.TryParse(id,out parsed))return 0;
                Thread.Sleep(80);result=Request("GET","/decision/"+id);
            }
            if(status)Console.WriteLine("Do AI");
            else if(result.Trim()!="{}"&&Field(result,"pending")==null)Console.WriteLine(result);
        } catch { /* Never block or fail the parent agent on transport/parser errors. */ }
        return 0;
    }
}
