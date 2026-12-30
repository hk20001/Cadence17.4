using CadenceZH;
using System;
using System.Reflection;
using System.Diagnostics;
using System.Drawing;
using System.Drawing.Imaging;
using System.Threading;
using System.Windows.Forms;
using System.Runtime.InteropServices;

internal static class Smoke {
    [DllImport("user32.dll",SetLastError=true,CharSet=CharSet.Unicode)]
    static extern IntPtr CreateDesktopW(string name,IntPtr device,IntPtr mode,uint flags,uint access,IntPtr security);
    [DllImport("user32.dll",SetLastError=true)]
    static extern bool SetThreadDesktop(IntPtr desktop);
    [DllImport("user32.dll",SetLastError=true)]
    static extern bool CloseDesktop(IntPtr desktop);
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
    static void Assert(bool value,string reason) {
        if(!value) throw new Exception(reason);
    }
    const BindingFlags member=BindingFlags.Instance|BindingFlags.NonPublic;
    static T Read<T>(Dashboard f, string field) {
        return (T)typeof(Dashboard).GetField(field,member).GetValue(f);
    }
    static void Capture(Dashboard f,string file) {
        using (var bmp=new Bitmap(f.Width,f.Height)){
            f.DrawToBitmap(bmp,new Rectangle(Point.Empty,f.Size));bmp.Save(file,ImageFormat.Png);
        }
    }
    static void CheckBackend() {
        Assert(Backend.Script==@"C:\CadenceZH\work\gui\fixture\manage.py","Unexpected target");
        foreach(var version in Backend.Versions) {
            var check=Backend.Run(false,version,"zh");
            Assert(check.ExitCode==0 && check.Log.StartsWith("本机测试 / check --version "+version),"check: "+version+" "+check.Log);
            foreach(var mode in Backend.Modes){
                var start=Backend.Build(true,version,mode);
                Assert(start.CreateNoWindow&&!start.UseShellExecute&&start.WindowStyle==ProcessWindowStyle.Hidden,"flag");
                var apply=Backend.Run(true,version,mode);
                if(mode=="before"&&version=="166") {
                    Assert(apply.ExitCode==3&&apply.Log.Length>512000&&apply.Log.StartsWith("模拟错误")&&apply.Log.EndsWith("模拟异常"),"pipe/error");
                } else Assert(apply.ExitCode==0,"exit: "+apply.Log);
                Assert(apply.Log.Contains("本机测试 / apply --version "+version+" --mode "+mode),"mode: "+mode);
            }
        }
        Assert(Backend.Run(true,"bad","zh").ExitCode==-1,"unknown version");
        Assert(Backend.Run(true,"174","bad").ExitCode==-1,"unknown mode");
        Console.WriteLine("PASS 3 checks, 12 applies (incl. nonzero + dual pipe stress), 2 rejected arguments.");
    }
    static void CheckPrivateDesktop() {
        Application.SetUnhandledExceptionMode(UnhandledExceptionMode.ThrowException);
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        using(var f=new Dashboard())
        using(var timer=new System.Windows.Forms.Timer()) {
            var versions=Read<Choice[]>(f,"versions");var modes=Read<Choice[]>(f,"modes");
            Assert(versions.Length==3&&versions[2].Checked&&modes.Length==4&&modes[1].Checked,"default");
            f.ShowInTaskbar=false;
            var elapsed=new Stopwatch();
            f.Shown+=delegate {
                Capture(f,"preview.png");
                foreach(var v in versions) {
                    v.Checked=true;
                    foreach(var m in modes) {
                        m.Checked=true;
                        foreach(var item in versions)Assert(item.Checked==(item==v),"version");
                        foreach(var item in modes)Assert(item.Checked==(item==m),"mode");
                    }
                }
                Read<ActionButton>(f,"check").PerformClick();
                elapsed.Start();
                Assert(!Read<ActionButton>(f,"apply").Enabled,"busy");
                timer.Start();
            };
            timer.Interval=40;
            timer.Tick+=delegate {
                Assert(elapsed.ElapsedMilliseconds<30000,"worker timeout");
                if(Read<bool>(f,"busy"))return;
                timer.Stop();
                Assert(Read<ActionButton>(f,"apply").Enabled,"completion");
                Assert(Read<TextBox>(f,"output").Text.Contains("检查通过"),"status");
                Capture(f,"release-result.png");
                f.Close();
            };
            Application.Run(f);
        }
    }
    [StructLayout(LayoutKind.Sequential,CharSet=CharSet.Unicode)]
    struct Startup {
        public int size;
        public string reserved,desktop,title;
        public uint x,y,cx,cy,sx,sy,attr,flags;
        public short show,pad;
        public IntPtr reserved2,input,output,error;
    }
    [StructLayout(LayoutKind.Sequential)]
    struct Proc {public IntPtr handle,thread;public uint pid,tid;}
    [DllImport("kernel32.dll",CharSet=CharSet.Unicode,SetLastError=true)]
    static extern bool CreateProcessW(string exe,System.Text.StringBuilder line,IntPtr pa,IntPtr ta,bool inherit,uint flags,IntPtr env,string cwd,ref Startup si,out Proc pi);
    [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
    [DllImport("kernel32.dll")] static extern uint WaitForSingleObject(IntPtr h,uint timeout);
    [DllImport("kernel32.dll")] static extern bool TerminateProcess(IntPtr h,uint code);
    [DllImport("kernel32.dll")] static extern bool GetExitCodeProcess(IntPtr h,out uint code);
    [DllImport("kernel32.dll")] static extern uint GetCurrentThreadId();
    [DllImport("user32.dll")] static extern IntPtr GetThreadDesktop(uint thread);
    [DllImport("user32.dll",CharSet=CharSet.Unicode,SetLastError=true)]
    static extern bool GetUserObjectInformationW(IntPtr obj,int index,System.Text.StringBuilder name,int size,out int needed);
    [STAThread] static int Main(string[] args) {
        SetProcessDPIAware();
        try {
            if(args.Length==1) {
                int needed;var name=new System.Text.StringBuilder(256);
                var current=GetThreadDesktop(GetCurrentThreadId());
                Assert(GetUserObjectInformationW(current,2,name,512,out needed)&&args[0].StartsWith("CadenceZH_GUI_TEST_")&&name.ToString()==args[0],"not a private desktop");
                CheckPrivateDesktop();
                return 0;
            }
            Assert(Backend.Script==@"C:\CadenceZH\manage.py","backend");
            var dname="CadenceZH_GUI_TEST_"+Guid.NewGuid().ToString("N");
            IntPtr desktop=CreateDesktopW(dname,IntPtr.Zero,IntPtr.Zero,0,0x1ff,IntPtr.Zero);
            Assert(desktop!=IntPtr.Zero,"CreateDesktop "+Marshal.GetLastWin32Error());
            try {
                var si=new Startup {size=Marshal.SizeOf(typeof(Startup)),desktop=dname};
                Proc p;
                var exe=Assembly.GetExecutingAssembly().Location;
                var line=new System.Text.StringBuilder("\""+exe+"\" "+dname);
                Assert(CreateProcessW(exe,line,IntPtr.Zero,IntPtr.Zero,false,0x08000000,IntPtr.Zero,Environment.CurrentDirectory,ref si,out p),"CreateProcess "+Marshal.GetLastWin32Error());
                try {
                    if(WaitForSingleObject(p.handle,36000)!=0){TerminateProcess(p.handle,2);throw new Exception("child timed out");}
                    uint code;Assert(GetExitCodeProcess(p.handle,out code)&&code==0,"child status "+code);
                }finally{CloseHandle(p.handle);CloseHandle(p.thread);}
            }finally{CloseDesktop(desktop);}
            Console.WriteLine("PASS STA private desktop: layout, radio exclusivity, check button, async result, busy state, exit.");
        }catch(Exception e){
            if(args.Length==1)System.IO.File.WriteAllText("smoke-error.log",e.ToString());
            else Console.Error.WriteLine("FAIL "+e);
            return 1;
        }
        return 0;
    }
}
