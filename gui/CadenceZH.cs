// .NET Framework 4, x64 Windows Forms. The only mutable operations are in manage.py.
using System;
using System.IO;
using System.Text;
using System.ComponentModel;
using System.Windows.Forms;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Diagnostics;
using System.Threading.Tasks;
using System.Runtime.InteropServices;

namespace CadenceZH {
internal static class Program {
    [DllImport("user32.dll")] static extern bool SetProcessDPIAware();
#if !LOCAL_TEST
    [STAThread] public static void Main() {
        SetProcessDPIAware();
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        Application.Run(new Dashboard());
    }
#endif
}

internal sealed class RunResult {
    public readonly int ExitCode;
    public readonly string Log;
    public RunResult(int code, string log) { ExitCode=code; Log=log; }
}

internal static class Backend {
    public const string Python=@"C:\CadenceZH\runtime\python.exe";
#if LOCAL_TEST
    public const string Root=@"C:\CadenceZH\work\gui\fixture";
#else
    public const string Root=@"C:\CadenceZH";
#endif
    public const string Script=Root+@"\manage.py";
    public const string Report=Root+@"\report.html";
    public static readonly string[] Versions={"174","166","both"};
    public static readonly string[] Modes={"bilingual","zh","en","before"};
    public static ProcessStartInfo Build(bool apply,string version,string mode) {
        if (Array.IndexOf(Versions,version)<0 || Array.IndexOf(Modes,mode)<0)
            throw new ArgumentException("设置项无效，请重新选择版本和语言。");
        var start = new ProcessStartInfo();
        start.FileName=Python;
        start.WorkingDirectory=Root;
        start.Arguments="-B -X utf8 \""+Script+"\" "+(apply?"apply":"check")+" --version "+version+(apply?" --mode "+mode:"");
        start.UseShellExecute=false;
        start.CreateNoWindow=true;
        start.WindowStyle=ProcessWindowStyle.Hidden;
        start.RedirectStandardOutput=true;
        start.RedirectStandardError=true;
        start.StandardOutputEncoding=new UTF8Encoding(false);
        start.StandardErrorEncoding=new UTF8Encoding(false);
        start.EnvironmentVariables["PYTHONIOENCODING"]="utf-8";
        start.EnvironmentVariables["PYTHONUTF8"]="1";
        return start;
    }
    public static RunResult Run(bool apply,string version,string mode) {
        if (!File.Exists(Python)) return new RunResult(-1,"找不到本地 Python 运行环境。\r\n"+Python);
        if (!File.Exists(Script)) return new RunResult(-1,"找不到管理脚本。\r\n"+Script);
        try {
            using (var p=new Process()) {
                p.StartInfo=Build(apply,version,mode);
                if (!p.Start()) return new RunResult(-1,"管理脚本无法启动。");
                // Drain both pipes concurrently to handle long reports and avoid a pipe deadlock.
                Task<string> stdout=Task.Factory.StartNew(delegate {return p.StandardOutput.ReadToEnd();});
                string errors=p.StandardError.ReadToEnd();
                p.WaitForExit();
                string output=stdout.Result.Trim();
                if (!String.IsNullOrWhiteSpace(errors))
                    output=(errors.Trim()+"\r\n"+output).Trim();
                return new RunResult(p.ExitCode,output.Replace("\r\n","\n").Replace("\n","\r\n"));
            }
        } catch(Exception ex) {return new RunResult(-1,ex.GetBaseException().Message);}
    }
}

internal static class Visual {
    public static Color Ink=Color.FromArgb(24,42,59);
    public static Color Slate=Color.FromArgb(75,95,111);
    public static Color Border=Color.FromArgb(214,224,230);
    public static Color Teal=Color.FromArgb(0,106,104);
    public static Color Tint=Color.FromArgb(231,246,243);
    public static Color Ghost=Color.FromArgb(242,246,248);
    public static GraphicsPath Box(RectangleF b,float radius) {
        var p=new GraphicsPath();
        float d=2*radius;
        p.AddArc(b.Left,b.Top,d,d,180,90);
        p.AddArc(b.Right-d,b.Top,d,d,270,90);
        p.AddArc(b.Right-d,b.Bottom-d,d,d,0,90);
        p.AddArc(b.Left,b.Bottom-d,d,d,90,90);
        p.CloseFigure();
        return p;
    }
    public static void FillBox(Graphics g,RectangleF b,float radius,Color fill,Color edge,float weight) {
        using(var path=Box(b,radius))
        using(var brush=new SolidBrush(fill))
        using(var pen=new Pen(edge,weight)) {
            g.FillPath(brush,path);
            if(edge.A!=0)g.DrawPath(pen,path);
        }
    }
    public static void TextIn(Graphics g,string s,Font font,Color c,Rectangle b,bool center=false) {
        var flags=TextFormatFlags.VerticalCenter|TextFormatFlags.SingleLine|TextFormatFlags.NoPrefix|TextFormatFlags.NoPadding|TextFormatFlags.EndEllipsis;
        TextRenderer.DrawText(g,s,font,b,c,flags|(center?TextFormatFlags.HorizontalCenter:TextFormatFlags.Left));
    }
}

internal sealed class Choice:RadioButton {
    bool over;
    public Choice() {
        SetStyle(ControlStyles.UserPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.AllPaintingInWmPaint,true);
        AutoSize=false; Cursor=Cursors.Hand; BackColor=Color.White;
    }
    protected override void OnMouseEnter(EventArgs e){base.OnMouseEnter(e);over=true;Invalidate();}
    protected override void OnMouseLeave(EventArgs e){base.OnMouseLeave(e);over=false;Invalidate();}
    protected override void OnCheckedChanged(EventArgs e){base.OnCheckedChanged(e);Invalidate();}
    protected override void OnPaint(PaintEventArgs e) {
        Graphics g=e.Graphics;
        g.SmoothingMode=SmoothingMode.AntiAlias;
        float scale=Height/43f;
        Color fg=!Enabled?Visual.Slate:Checked?Visual.Teal:Visual.Ink;
        Color border=Checked?Visual.Teal:over&&Enabled?Color.FromArgb(128,170,177):Visual.Border;
        Visual.FillBox(g,new RectangleF(1,1,Width-2,Height-2),7*scale,
            Checked?Visual.Tint:over&&Enabled?Visual.Ghost:Color.White,border,(Checked?1.55f:1f)*scale);
        int delta=Checked?(int)(8*scale):0;
        Visual.TextIn(g,Text,Font,fg,new Rectangle(delta,0,Width-delta,Height),true);
        if (Checked) {
            float x=Width/2f-TextRenderer.MeasureText(g,Text,Font,Size.Empty,TextFormatFlags.NoPadding).Width/2f-15*scale;
            float y=Height/2f;
            using(var pen=new Pen(fg,2*scale)) {
                pen.StartCap=pen.EndCap=LineCap.Round;
                g.DrawLines(pen,new[]{new PointF(x,y),new PointF(x+3.8f*scale,y+3.8f*scale),new PointF(x+10*scale,y-4*scale)});
            }
        }
        if(Focused&&ShowFocusCues)ControlPaint.DrawFocusRectangle(g,Rectangle.Inflate(ClientRectangle,-5,-5));
    }
}

internal sealed class ActionButton:Button {
    public bool Primary;
    bool over;
    public ActionButton() {
        SetStyle(ControlStyles.UserPaint|ControlStyles.OptimizedDoubleBuffer|ControlStyles.AllPaintingInWmPaint,true);
        FlatStyle=FlatStyle.Flat;FlatAppearance.BorderSize=0;
        Cursor=Cursors.Hand;UseVisualStyleBackColor=false;BackColor=Visual.Ghost;
    }
    protected override void OnMouseEnter(EventArgs e){base.OnMouseEnter(e);over=true;Invalidate();}
    protected override void OnMouseLeave(EventArgs e){base.OnMouseLeave(e);over=false;Invalidate();}
    protected override void OnPaint(PaintEventArgs e) {
        var g=e.Graphics;
        g.SmoothingMode=SmoothingMode.AntiAlias;g.Clear(BackColor);
        float scale=Height/43f;
        Color fill=!Enabled?Color.FromArgb(226,232,236):Primary?(over?Color.FromArgb(0,85,85):Visual.Teal):(over?Visual.Tint:Color.White);
        Visual.FillBox(g,new RectangleF(1,1,Width-2,Height-2),7*scale,fill,Primary?Color.Transparent:Visual.Border,scale);
        Visual.TextIn(g,Text,Font,!Enabled?Visual.Slate:Primary?Color.White:Visual.Ink,ClientRectangle,true);
        if(Focused&&ShowFocusCues)ControlPaint.DrawFocusRectangle(g,Rectangle.Inflate(ClientRectangle,-5,-5));
    }
}

internal sealed class Dashboard:Form {
    readonly float ui;
    readonly Font title,section,body,small,action;
    readonly Choice[] versions,modes;
    readonly ActionButton apply,check,report;
    readonly TextBox output;
    readonly Panel versionBox,languageBox;
    bool busy,failed;
    string state="等待操作";
    readonly string[] hints={
        "主菜单同时显示中文和英文。宽度有限的控件会优先显示中文。",
        "优先显示中文，保留必要的产品名、命令名和专业缩写。",
        "使用英文资源。恢复安装前可找回原有汉化和表单。",
        "按所选版本还原本工具首次安装前的资源，可能包含原来的汉化内容。"
    };
    int Px(float n){return (int)Math.Round(n*ui);}
    Rectangle R(float x,float y,float w,float h){return new Rectangle(Px(x),Px(y),Px(w),Px(h));}
    Font F(float n,FontStyle style=FontStyle.Regular){return new Font("Microsoft YaHei UI",n*ui,style,GraphicsUnit.Pixel);}
    public Dashboard() {
        AutoScaleMode=AutoScaleMode.None;
        FormBorderStyle=FormBorderStyle.FixedSingle;
        MaximizeBox=false;MinimizeBox=true;
        StartPosition=FormStartPosition.CenterScreen;
        Text="Cadence 中文管理器";
        BackColor=Visual.Ghost;
        DoubleBuffered=true;
        try {Icon=Icon.ExtractAssociatedIcon(Application.ExecutablePath);}catch{}
        var screen=Screen.PrimaryScreen.WorkingArea;
        using(var g=CreateGraphics())ui=Math.Min(g.DpiX/96f,Math.Min((screen.Height-60f)/606f,(screen.Width-32f)/766f));
        ClientSize=new Size(Px(766),Px(606));
        title=F(25,FontStyle.Bold);section=F(16,FontStyle.Bold);
        body=F(14);small=F(13);action=F(15,FontStyle.Bold);
        Font=body;
        versionBox=new Panel { Bounds=R(46,154,674,43),BackColor=Color.White,AccessibleName="适用版本",TabIndex=0 };
        languageBox=new Panel { Bounds=R(46,252,674,43),BackColor=Color.White,AccessibleName="界面语言",TabIndex=1 };
        Controls.Add(versionBox);Controls.Add(languageBox);
        versions=AddChoices(versionBox,new[]{"17.4","16.6","两个版本"},2);
        modes=AddChoices(languageBox,new[]{"中英双语","中文优先","英文","恢复安装前"},1);
        foreach(var c in modes)c.CheckedChanged+=delegate {Invalidate();};
        foreach(var c in versions)c.CheckedChanged+=delegate {Invalidate();};
        apply=AddAction("应用",R(607,538,135,43),true,2);
        check=AddAction("检查",R(493,538,102,43),false,3);
        report=AddAction("查看报告",R(24,538,125,43),false,4);
        output=new TextBox {
            Bounds=R(46,402,675,94),BackColor=Color.White,ForeColor=Visual.Slate,Font=small,
            ReadOnly=true,Multiline=true,WordWrap=true,
            ScrollBars=ScrollBars.Vertical,BorderStyle=BorderStyle.None,
            AccessibleName="操作结果",TabIndex=5
        };
        output.Text="应用前请保存工作，关闭所选版本的 Cadence 程序。完成后重新打开即可生效。\r\n检查只读取安装状态。详细适配范围见报告。";
        Controls.Add(output);
        apply.Click+=delegate {Run(true);};
        check.Click+=delegate {Run(false);};
        report.Click+=delegate {OpenReport();};
        FormClosing+=delegate(object sender,FormClosingEventArgs e){
            if(busy && e.CloseReason==CloseReason.UserClosing) {
                e.Cancel=true;
                MessageBox.Show(this,"操作仍在进行。请等待结果显示后再关闭。",Text,MessageBoxButtons.OK,MessageBoxIcon.Information);
            }
        };
    }
    protected override void Dispose(bool disposing) {
        base.Dispose(disposing);
        if (disposing) foreach(var font in new[]{title,section,body,small,action})if(font!=null)font.Dispose();
    }
    Choice[] AddChoices(Panel p,string[] labels,int selected){
        var arr=new Choice[labels.Length];
        int gap=Px(10),w=(p.ClientSize.Width+gap)/labels.Length;
        for (int i=0;i<arr.Length;i++) {
            arr[i]=new Choice{
                Text=labels[i],AccessibleName=labels[i],TabIndex=i,Font=body,
                Bounds=new Rectangle(i*w,0,i==arr.Length-1?p.ClientSize.Width-i*w:w-gap,p.Height),
                Checked=i==selected
            };
            p.Controls.Add(arr[i]);
        }
        return arr;
    }
    ActionButton AddAction(string caption,Rectangle b,bool primary,int tab) {
        var c=new ActionButton {Text=caption,AccessibleName=caption,Primary=primary,Font=primary?action:body,Bounds=b,TabIndex=tab};
        Controls.Add(c);
        return c;
    }
    int Chosen(Choice[] group) {
        for (int i=0;i<group.Length;i++)if(group[i].Checked)return i;
        return 0;
    }
    void DrawLabel(Graphics g,string name,Font f,Color color,int x,int y,int w,int h){
        Visual.TextIn(g,name,f,color,R(x,y,w,h));
    }
    protected override void OnPaint(PaintEventArgs e){
        base.OnPaint(e);
        if(modes==null)return;
        var g=e.Graphics;g.SmoothingMode=SmoothingMode.AntiAlias;
        Visual.FillBox(g,R(25,22,53,53),12*ui,Visual.Teal,Color.Transparent,0);
        using(var p=new Pen(Color.White,2.4f*ui)){
            p.StartCap=p.EndCap=LineCap.Round;
            g.DrawLines(p,new[]{new Point(Px(39),Px(39)),new Point(Px(50),Px(39)),new Point(Px(60),Px(49)),new Point(Px(67),Px(49))});
            g.DrawLines(p,new[]{new Point(Px(36),Px(50)),new Point(Px(44),Px(50)),new Point(Px(53),Px(59)),new Point(Px(64),Px(59))});
            g.DrawEllipse(p,R(34,36,6,6));g.DrawEllipse(p,R(64,56,6,6));
        }
        DrawLabel(g,"Cadence 中文管理器",title,Visual.Ink,94,17,500,35);
        DrawLabel(g,"主菜单、表单、Capture 和约束管理器的中文覆盖范围因版本而异。",small,Visual.Slate,95,52,640,25);
        Visual.FillBox(g,R(24,97,718,248),12*ui,Color.White,Visual.Border,ui);
        DrawLabel(g,"选择版本",section,Visual.Ink,47,113,330,30);
        DrawLabel(g,"界面语言",section,Visual.Ink,47,212,330,30);
        DrawLabel(g,hints[Chosen(modes)],small,Visual.Slate,47,303,680,28);
        Visual.FillBox(g,R(24,361,718,157),12*ui,Color.White,Visual.Border,ui);
        Color stateColor=failed?Color.FromArgb(174,66,39):busy?Color.FromArgb(43,94,164):Visual.Teal;
        using(var pen=new SolidBrush(stateColor)){g.FillEllipse(pen,R(47,381,9,9));}
        DrawLabel(g,state,section,stateColor,65,369,639,32);
    }
    void UpdateState(string label,string info,bool problem) {
        state=label;failed=problem;output.Text=info;output.Select(0,0);output.ScrollToCaret();Invalidate();
    }
    void SetBusy(bool value) {
        busy=value;
        apply.Enabled=check.Enabled=report.Enabled=versionBox.Enabled=languageBox.Enabled=!busy;
        UseWaitCursor=busy;Invalidate();
    }
    void Run(bool change) {
        if(busy)return;
        int vi=Chosen(versions),mi=Chosen(modes);
        string selection=versions[vi].Text+(change?" · "+modes[mi].Text:"");
        if(change && MessageBox.Show(this,"即将应用 "+selection+"。\r\n\r\n请确认已保存工程并关闭所选版本的 Cadence 程序。继续吗？",
            "应用语言设置",MessageBoxButtons.OKCancel,MessageBoxIcon.Question,MessageBoxDefaultButton.Button2)!=DialogResult.OK)return;
        SetBusy(true);
        UpdateState(change?"正在应用 · "+selection:"正在检查 · "+selection,"请等待操作完成。",false);
        var job=new BackgroundWorker();
        job.DoWork+=delegate(object sender,DoWorkEventArgs e){e.Result=Backend.Run(change,Backend.Versions[vi],Backend.Modes[mi]);};
        job.RunWorkerCompleted+=delegate(object sender,RunWorkerCompletedEventArgs e){
            SetBusy(false);
            var result=e.Error!=null ? new RunResult(-1,e.Error.GetBaseException().Message) : (RunResult)e.Result;
            bool bad=result.ExitCode!=0;
            string label=bad?(change?"应用未完成":"检查发现问题"):(change?"应用完成":"检查完成");
            string log=result.Log;
            if(String.IsNullOrWhiteSpace(log))log=bad?"管理脚本没有返回详细信息。":"管理脚本已正常执行。";
            UpdateState(label+" · "+selection+(bad?"  (返回码 "+result.ExitCode+")":""),log,bad);
            job.Dispose();
        };
        job.RunWorkerAsync();
    }
    void OpenReport(){
        if(busy)return;
        if(!File.Exists(Backend.Report)){
            UpdateState("未找到报告",Backend.Report,true);return;
        }
        try { Process.Start(new ProcessStartInfo(Backend.Report){UseShellExecute=true}); }
        catch(Exception ex){UpdateState("无法打开报告",ex.Message,true);}
    }
}
}

