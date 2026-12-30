using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.IO;
using CadenceZH;

internal static class IconMaker {
    static byte[] Render(int size) {
        using (var img = new Bitmap(size, size))
        using (var data = new MemoryStream())
        using (var w = new BinaryWriter(data)) {
            using (var g = Graphics.FromImage(img)) {
                g.SmoothingMode = SmoothingMode.AntiAlias;
                g.ScaleTransform(size / 55f, size / 55f);
                Visual.FillBox(g,new RectangleF(1,1,53,53),12,Visual.Teal,Color.Transparent,0);
                using(var p=new Pen(Color.White, size<=24 ? 3.4f : 2.6f)){
                    p.StartCap=p.EndCap=LineCap.Round;
                    g.DrawLines(p,new[]{new Point(15,18),new Point(26,18),new Point(36,28),new Point(43,28)});
                    g.DrawLines(p,new[]{new Point(12,29),new Point(20,29),new Point(29,38),new Point(40,38)});
                    g.DrawEllipse(p,10,15,6,6);g.DrawEllipse(p,40,35,6,6);
                }
            }
            // ICO DIB, 32-bit BGRA with a padded 1-bit AND mask
            int andStride=((size+31)/32)*4;
            w.Write(40); w.Write(size); w.Write(size*2); w.Write((ushort)1); w.Write((ushort)32);
            w.Write(0); w.Write(size*size*4 + andStride*size);
            w.Write(0); w.Write(0); w.Write(0); w.Write(0);
            byte[] mask=new byte[andStride*size];
            for(int j=0;j<size;j++)for(int i=0;i<size;i++){
                var col=img.GetPixel(i,size-1-j);
                w.Write(col.ToArgb());
                if(col.A==0)mask[j*andStride+i/8]|=(byte)(128>>(i%8));
            }
            w.Write(mask); return data.ToArray();
        }
    }
    static void Main() {
        var sizes=new[]{16,20,24,32,40,48,64,128,256};
        using (var w = new BinaryWriter(File.Create("CadenceZH.ico"))) {
            w.Write((ushort)0); w.Write((ushort)1); w.Write((ushort)sizes.Length);
            var frames=new List<byte[]>();
            int offset=6+sizes.Length*16;
            foreach(int n in sizes) {
                byte[] b=Render(n); frames.Add(b);
                w.Write((byte)(n%256)); w.Write((byte)(n%256)); w.Write((ushort)0);
                w.Write((ushort)1); w.Write((ushort)32); w.Write(b.Length); w.Write(offset); offset+=b.Length;
            }
            foreach(byte[] frame in frames)w.Write(frame);
        }
    }
}
