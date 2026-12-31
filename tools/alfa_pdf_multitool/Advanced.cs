using System;
using System.Collections.Generic;
using System.Drawing;
using System.Globalization;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;
using System.Web.Script.Serialization;

static class AdvancedFlow
{
    internal static readonly JavaScriptSerializer Json = new JavaScriptSerializer { MaxJsonLength = int.MaxValue };
    internal static Button Button(string s) { return new Button { Text=s, AutoSize=true, MinimumSize=new Size(94,32), Margin=new Padding(4), Padding=new Padding(5,0,5,0) }; }
    internal static Label Label(string s) { return new Label { Text=s, AutoSize=true, Margin=new Padding(5,9,5,2) }; }
    internal static string Q(string s) { return "\"" + s + "\""; }
    internal static Task<string> Call(string args, Action<string> line)
    {
        return Task.Run(async () => {
            using (var p = new Process()) {
                p.StartInfo = new ProcessStartInfo(Path.Combine(Application.StartupPath,@"runtime\python.exe"),"-B advanced.py "+args) {
                    WorkingDirectory=Application.StartupPath, UseShellExecute=false, CreateNoWindow=true,
                    RedirectStandardOutput=true, RedirectStandardError=true, StandardOutputEncoding=Encoding.UTF8, StandardErrorEncoding=Encoding.UTF8
                };
                p.Start(); var err=p.StandardError.ReadToEndAsync(); var result=new StringBuilder(); string s;
                while((s=await p.StandardOutput.ReadLineAsync())!=null) { result.AppendLine(s); if(line!=null) line(s); }
                p.WaitForExit(); string error=await err;
                if(p.ExitCode!=0) throw new InvalidOperationException(error.Trim());
                return result.ToString().Trim();
            }
        });
    }
    internal static Task<string> Config(string work,string cmd,object data,Action<string> line)
    {
        string file=Path.Combine(work,Guid.NewGuid().ToString("N")+".json");
        File.WriteAllText(file,Json.Serialize(data),new UTF8Encoding(false));
        return Call(cmd+" "+Q(file),line);
    }
    internal static string[] Sources(string[] paths)
    {
        return paths.SelectMany(p=>Directory.Exists(p)?Directory.EnumerateFiles(p,"*.pdf",SearchOption.AllDirectories):new[]{p})
            .Where(p=>File.Exists(p)&&Path.GetExtension(p).Equals(".pdf",StringComparison.OrdinalIgnoreCase)&&!p.Split(Path.DirectorySeparatorChar).Any(part=>part.StartsWith("ALFA_Cikti",StringComparison.OrdinalIgnoreCase)||part=="ALFA İşlem"||part.StartsWith("ALFA_YEDEK",StringComparison.OrdinalIgnoreCase)||part.StartsWith("ALFA_Rapor",StringComparison.OrdinalIgnoreCase)))
            .Select(Path.GetFullPath).Distinct(StringComparer.OrdinalIgnoreCase).OrderBy(p=>p,StringComparer.OrdinalIgnoreCase).ToArray();
    }
    public static void Open(Form owner,string mode,string[] paths)
    {
        try {
            var sources=Sources(paths);
            if(sources.Length==0) { MessageBox.Show(owner,"PDF bulunamadı.");return; }
            using(var setup=new AdvancedSettings(mode,sources.Length)) {
                if(setup.ShowDialog(owner)!=DialogResult.OK)return;
                using(var progress=new AdvancedProgress(mode,sources,setup))progress.ShowDialog(owner);
            }
        } catch(Exception e) { MessageBox.Show(owner,e.Message,"PDF işlemi",MessageBoxButtons.OK,MessageBoxIcon.Warning); }
    }
}
class AdvancedSettings : Form
{
    public Dictionary<string,object> Options;
    public string Excel,Covers,Output,Code;
    readonly string mode;
    readonly TextBox excel=new TextBox{Width=380},covers=new TextBox{Width=380},output=new TextBox{Width=380},code=new TextBox{Width=100};
    readonly NumericUpDown smartLevel=new NumericUpDown{Minimum=1,Maximum=3,Value=1,Width=65},cleanLevel=new NumericUpDown{Minimum=1,Maximum=2,Value=1,Width=65};
    readonly CheckBox smart=new CheckBox{Text="Akıllı Netleştirme (koyulaştırma + ince yazı kalınlaştırma)",AutoSize=true,Checked=true},clean=new CheckBox{Text="Tarama gölgesi / silik leke / kâğıt tonu temizliği",AutoSize=true,Checked=true},ocrSearch=new CheckBox{Text="Aranabilir PDF (OCR metin katmanı)",AutoSize=true,Checked=true},autoOrient=new CheckBox{Text="OCR ile güvenli 90° / 180° yön düzeltme",AutoSize=true,Checked=true};
    readonly ComboBox language=new ComboBox{DropDownStyle=ComboBoxStyle.DropDownList,Width=150};
    readonly NumericUpDown bg=new NumericUpDown{Minimum=0,Maximum=6,Value=0,Width=65},fg=new NumericUpDown{Minimum=0,Maximum=6,Value=0,Width=65},weight=new NumericUpDown{Minimum=0,Maximum=2,Width=65};
    readonly CheckBox vector=new CheckBox{Text="OCR ile metin alanlarını vektörleştir",AutoSize=true,Checked=true},invert=new CheckBox{Text="Renkleri ters çevir",AutoSize=true},deskew=new CheckBox{Text="Eğik tarama yazılarını düzelt (deskew)",AutoSize=true,Checked=true},sharp=new CheckBox{Text="Keskinlik artır",AutoSize=true},portrait=new CheckBox{Text="Tüm yatay sayfaları 90° çevir (isteğe bağlı)",AutoSize=true};
    readonly ComboBox dpi=new ComboBox{DropDownStyle=ComboBoxStyle.DropDownList,Width=100};
    FlowLayoutPanel list;
    string PreferenceFile {get{return Path.Combine(Application.StartupPath,"advanced-"+mode.ToLowerInvariant()+".json");}}
    public AdvancedSettings(string m,int n)
    {
        mode=m; Text=m=="FULL"?"Full-Course · işlem ayarları":m=="OPT"?"PDF optimizasyon ayarları":"PDF Crop · çıktı ayarları";
        Font=new Font("Segoe UI",10); AutoScaleMode=AutoScaleMode.Font; StartPosition=FormStartPosition.CenterParent; Size=new Size(670,650); MinimumSize=new Size(560,450);
        list=new FlowLayoutPanel{Dock=DockStyle.Fill,FlowDirection=FlowDirection.TopDown,WrapContents=false,AutoScroll=true,Padding=new Padding(12)};
        Controls.Add(list);
        list.Controls.Add(AdvancedFlow.Label(n+" PDF seçildi. Orijinal dosyalara dokunulmaz."));
        string desktop=Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
        output.Text=Path.Combine(desktop,m=="FULL"?"ALFA İşlem":m=="OPT"?"ALFA_Cikti_Optimization":"ALFA_Cikti_Crop");
        if(m!="CROP"){
            dpi.Items.AddRange(new object[]{"300","400","600"});dpi.SelectedIndex=0;
            Row("Çözünürlük (ppi)",dpi);
            list.Controls.Add(smart);Row("Netleştirme seviyesi (1: Hafif)",smartLevel);
            list.Controls.Add(clean);Row("Leke/ton temizliği (1: Hafif)",cleanLevel);
            list.Controls.Add(deskew);
            list.Controls.Add(vector);list.Controls.Add(ocrSearch);list.Controls.Add(autoOrient);
            language.Items.AddRange(new object[]{"Türkçe + İngilizce","Türkçe","İngilizce"});language.SelectedIndex=0;Row("OCR dili",language);
            var ocrInstall=AdvancedFlow.Button("OCR kur / dil paketlerini yükle");
            ocrInstall.Click+=(s,e)=>{try{Process.Start(Path.Combine(Application.StartupPath,"OCR_KUR.cmd"));}catch(Exception ex){MessageBox.Show(this,ex.Message);}};
            list.Controls.Add(ocrInstall);
            list.Controls.Add(new Label{Text="İlk OCR kullanımı için bir defa Tesseract ve dil paketi gerekir. OCR kapalıysa yerel netleştirme yine çalışır.",AutoSize=true,MaximumSize=new Size(575,0)});
            Row("Arka plan beyazlatma (0–6)",bg);
            Row("Metni siyahlaştırma (0–6)",fg);
            Row("Metni kalınlaştırma (0–2)",weight);
            list.Controls.Add(sharp);list.Controls.Add(invert);list.Controls.Add(portrait);
            smart.CheckedChanged+=(s,e)=>UpdateProfile();clean.CheckedChanged+=(s,e)=>UpdateProfile();
            list.Controls.Add(new Label{Text="Hafif profil renkli şekilleri korumayı hedefler; vektör izleme yalnız OCR metin alanlarında yapılır. Aranabilir metin katmanı görünümü değiştirmez.",AutoSize=true,MaximumSize=new Size(575,0)});
        }
        if(m=="FULL"){
            covers.Text=Path.Combine(desktop,"KAPAKLAR");
            PathRow("Excel listesi (.xlsx / .csv)",excel,false);
            PathRow("KAPAKLAR klasörü",covers,true);
            if(n==1)Row("Kitap kodu (isteğe bağlı)",code);
            list.Controls.Add(new Label{Text="84 sayfalık parçalar → optimizasyon → Q85 → kırpma/yön onayı → A4 + kapak. PDF ve kapak aynı sayısal kodla eşleşir.",AutoSize=true,MaximumSize=new Size(575,0)});
        }
        if(m=="CROP")list.Controls.Add(AdvancedFlow.Label("PDF kalitesi ve metin korunur; kırpma gizli içeriği güvenlik amaçlı silmez."));
        PathRow("Çıktı klasörü",output,true);
        var go=AdvancedFlow.Button("Devam et");go.BackColor=Color.FromArgb(200,225,245);go.Click+=(s,e)=>Save();
        var cancel=AdvancedFlow.Button("Vazgeç");cancel.Click+=(s,e)=>{DialogResult=DialogResult.Cancel;Close();};
        var buttons=new FlowLayoutPanel{AutoSize=true};buttons.Controls.Add(go);buttons.Controls.Add(cancel);list.Controls.Add(buttons);
        AcceptButton=go;CancelButton=cancel;
        RestorePrefs();UpdateProfile();
    }
    void UpdateProfile(){fg.Enabled=weight.Enabled=!smart.Checked;smartLevel.Enabled=smart.Checked;cleanLevel.Enabled=clean.Checked;}
    string OcrLanguage(){return language.SelectedIndex==1?"tur":language.SelectedIndex==2?"eng":"tur+eng";}
    void Row(string title,Control c){var r=new FlowLayoutPanel{AutoSize=true,WrapContents=false};var l=AdvancedFlow.Label(title);l.AutoSize=false;l.Width=260;r.Controls.Add(l);r.Controls.Add(c);list.Controls.Add(r);}
    void PathRow(string title,TextBox box,bool dir){
        list.Controls.Add(AdvancedFlow.Label(title));var r=new FlowLayoutPanel{AutoSize=true,WrapContents=false};r.Controls.Add(box);
        var b=AdvancedFlow.Button("Seç…");r.Controls.Add(b);list.Controls.Add(r);
        b.Click+=(s,e)=>{if(dir){using(var d=new FolderBrowserDialog()){if(Directory.Exists(box.Text))d.SelectedPath=box.Text;if(d.ShowDialog(this)==DialogResult.OK)box.Text=d.SelectedPath;}}
        else using(var d=new OpenFileDialog{Filter="Excel veya CSV|*.xlsx;*.csv"}){if(d.ShowDialog(this)==DialogResult.OK)box.Text=d.FileName;}};
    }
    void RestorePrefs(){
        try{
            if(!File.Exists(PreferenceFile))return;
            var d=AdvancedFlow.Json.Deserialize<Dictionary<string,object>>(File.ReadAllText(PreferenceFile,Encoding.UTF8));
            object v;
            if(d.TryGetValue("excel",out v)&&v is string)excel.Text=(string)v;
            if(d.TryGetValue("covers",out v)&&v is string)covers.Text=(string)v;
            if(d.TryGetValue("output",out v)&&v is string)output.Text=(string)v;
            if(d.TryGetValue("options",out v)&&v is Dictionary<string,object>){
                var o=(Dictionary<string,object>)v;
                if(o.TryGetValue("dpi",out v)&&dpi.Items.Contains(Convert.ToString(v)))dpi.SelectedItem=Convert.ToString(v);
                if(o.TryGetValue("background",out v))bg.Value=Math.Min(bg.Maximum,Math.Max(bg.Minimum,Convert.ToDecimal(v)));
                if(o.TryGetValue("text",out v))fg.Value=Math.Min(fg.Maximum,Math.Max(fg.Minimum,Convert.ToDecimal(v)));
                if(o.TryGetValue("weight",out v))weight.Value=Math.Min(weight.Maximum,Math.Max(weight.Minimum,Convert.ToDecimal(v)));
                if(o.TryGetValue("vector",out v))vector.Checked=Convert.ToBoolean(v);
                if(o.TryGetValue("invert",out v))invert.Checked=Convert.ToBoolean(v);
                if(o.TryGetValue("deskew",out v))deskew.Checked=Convert.ToBoolean(v);
                if(o.TryGetValue("sharp",out v))sharp.Checked=Convert.ToBoolean(v);
                if(o.TryGetValue("portrait",out v))portrait.Checked=Convert.ToBoolean(v);
                // Migrate older profile settings while preserving folder selections and DPI.
                if(o.ContainsKey("smart")){
                    smart.Checked=Convert.ToBoolean(o["smart"]);
                    if(o.TryGetValue("smart_strength",out v))smartLevel.Value=Math.Min(3,Math.Max(1,Convert.ToDecimal(v)));
                    if(o.TryGetValue("scan_clean",out v))clean.Checked=Convert.ToBoolean(v);
                    if(o.TryGetValue("clean_strength",out v))cleanLevel.Value=Math.Min(2,Math.Max(1,Convert.ToDecimal(v)));
                    if(o.TryGetValue("ocr",out v))ocrSearch.Checked=Convert.ToBoolean(v);
                    if(o.TryGetValue("auto_orient",out v))autoOrient.Checked=Convert.ToBoolean(v);
                    if(o.TryGetValue("ocr_lang",out v))language.SelectedIndex=Convert.ToString(v)=="tur"?1:Convert.ToString(v)=="eng"?2:0;
                }else if(mode!="CROP"){vector.Checked=deskew.Checked=true;portrait.Checked=false;bg.Value=0;sharp.Checked=false;}
            }
        }catch{}
    }
    async void Save(){
        if(String.IsNullOrWhiteSpace(output.Text)||(mode=="FULL"&&(!File.Exists(excel.Text)||!Directory.Exists(covers.Text)))){MessageBox.Show(this,"Çıktı klasörünü, Excel listesini ve kapak klasörünü kontrol edin.");return;}
        if(mode=="FULL"&&code.Text.Trim().Length>0&&!code.Text.Trim().All(Char.IsDigit)){MessageBox.Show(this,"Kitap kodu yalnızca rakam olmalı.");return;}
        if(mode!="CROP"&&(ocrSearch.Checked||vector.Checked||autoOrient.Checked)){
            try{Enabled=false;await AdvancedFlow.Call("ocr-check "+OcrLanguage(),null);}
            catch(Exception e){MessageBox.Show(this,e.Message+"\nOCR kurulum düğmesini kullanın veya OCR, vektör ve otomatik yön seçeneklerini kapatın.","OCR kurulumu");return;}
            finally{Enabled=true;}
        }
        Excel=excel.Text;Covers=covers.Text;Output=output.Text;Code=code.Text.Trim();
        Options=new Dictionary<string,object>{{"dpi",dpi.SelectedItem==null?300:Int32.Parse((string)dpi.SelectedItem)},{"background",(int)bg.Value},{"text",(int)fg.Value},{"weight",(int)weight.Value},{"vector",vector.Checked},{"invert",invert.Checked},{"deskew",deskew.Checked},{"sharp",sharp.Checked},{"portrait",portrait.Checked},{"smart",smart.Checked},{"smart_strength",(int)smartLevel.Value},{"scan_clean",clean.Checked},{"clean_strength",(int)cleanLevel.Value},{"ocr",ocrSearch.Checked},{"ocr_guided",vector.Checked},{"auto_orient",autoOrient.Checked},{"ocr_lang",OcrLanguage()}};
        try{File.WriteAllText(PreferenceFile,AdvancedFlow.Json.Serialize(new{excel=Excel,covers=Covers,output=Output,options=Options}),new UTF8Encoding(false));}catch{}
        DialogResult=DialogResult.OK;Close();
    }
}
class AdvancedProgress : Form
{
    readonly string mode; readonly string[] sources; readonly AdvancedSettings setup;
    readonly ListBox log=new ListBox{Dock=DockStyle.Fill,HorizontalScrollbar=true};
    readonly Button cancel=AdvancedFlow.Button("Durdur");
    string work,stop; bool running,cancelled; int ok,failed;
    public AdvancedProgress(string m,string[] src,AdvancedSettings settings){
        mode=m;sources=src;setup=settings;Text="ALFA · "+(mode=="FULL"?"Full-Course":mode=="OPT"?"Optimization":"Crop");
        Font=new Font("Segoe UI",10);AutoScaleMode=AutoScaleMode.Font;Size=new Size(720,440);StartPosition=FormStartPosition.CenterParent;
        var panel=new FlowLayoutPanel{Dock=DockStyle.Bottom,Height=52,Padding=new Padding(8)};panel.Controls.Add(cancel);Controls.Add(log);Controls.Add(panel);
        cancel.Click+=(s,e)=>{if(!running){Close();return;}cancelled=true;cancel.Enabled=false;if(stop!=null)File.WriteAllText(stop,"");Add("Durduruluyor…");};
        Shown+=async(s,e)=>await Run();
        FormClosing+=(s,e)=>{if(running){e.Cancel=true;MessageBox.Show(this,"Önce işlemi durdurun.");}};
    }
    void Add(string s){if(IsDisposed)return;if(InvokeRequired){BeginInvoke(new Action<string>(Add),s);return;}log.Items.Add(s);log.TopIndex=log.Items.Count-1;}
    async Task Run(){
        running=true;
        try{
            Directory.CreateDirectory(setup.Output);
            work=Path.Combine(Path.GetTempPath(),"ALFA_PDF_"+Guid.NewGuid().ToString("N"));Directory.CreateDirectory(work);stop=Path.Combine(work,"stop");
            var destinations=new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            for(int k=0;k<sources.Length&&!cancelled;k++){
                string src=sources[k],prepared=src,cover=null,dest=Path.Combine(setup.Output,Path.GetFileName(src));
                string staged=Path.Combine(work,"book-"+k+".pdf");
                try{
                    Add((k+1)+"/"+sources.Length+" · "+Path.GetFileName(src));
                    if(mode=="FULL"){
                        string result=await AdvancedFlow.Config(work,"match",new{src=src,excel=setup.Excel,covers=setup.Covers,code=setup.Code},null);
                        var match=AdvancedFlow.Json.Deserialize<Dictionary<string,string>>(result);dest=Path.Combine(setup.Output,match["name"]);cover=match["cover"];
                    }
                    if(!destinations.Add(dest)||File.Exists(dest))throw new IOException("Hedef mevcut veya aynı kod ikinci kez seçildi: "+dest);
                    if(mode!="CROP"){
                        await AdvancedFlow.Config(work,"prepare",new{src=src,dest=staged,options=setup.Options,full=mode=="FULL",stop=stop},Add);
                        prepared=staged;
                    }
                    if(cancelled)break;
                    if(mode=="OPT"){
                        // Copy then publish without overwrite, even across volumes.
                        string partial=Path.Combine(setup.Output,Guid.NewGuid().ToString("N")+".tmp");
                        try{File.Copy(prepared,partial,false);if(cancelled)break;File.Move(partial,dest);}finally{if(File.Exists(partial))File.Delete(partial);}
                    } else {
                        using(var review=new CropReview(prepared,work,Path.GetFileName(src),mode=="FULL")){
                            if(review.ShowDialog(this)!=DialogResult.OK){Add("Kırpma onaylanmadı; dosya atlandı.");continue;}
                            await AdvancedFlow.Config(work,"finish",new{src=prepared,dest=dest,edits=review.Edits(),full=mode=="FULL",cover=cover,stop=stop,options=setup.Options},Add);
                        }
                    }
                    ok++;Add("Tamamlandı · "+dest);
                } catch(Exception e){if(!cancelled){failed++;Add("HATA · "+e.Message);}}
                finally{if(File.Exists(staged))File.Delete(staged);}
            }
        }catch(Exception e){failed++;Add("HATA · "+e.Message);}
        finally{
            running=false;cancel.Enabled=true;cancel.Text="Kapat";Add((cancelled?"Durduruldu":"Bitti")+" · "+ok+" başarılı / "+failed+" hata");
            try{File.AppendAllLines(Path.Combine(setup.Output,"islem.log"),log.Items.Cast<string>().ToArray(),Encoding.UTF8);}catch{}
            try{if(work!=null)Directory.Delete(work,true);}catch{}
            var show=AdvancedFlow.Button("Çıktıları aç");show.Click+=(s,e)=>Process.Start("explorer.exe",AdvancedFlow.Q(setup.Output));cancel.Parent.Controls.Add(show);
        }
    }
}
class PageEdit { public int rotation{get;set;} public double[] crop{get;set;} public PageEdit(){crop=new double[]{0,0,1,1};} }
class CropCanvas : Control
{
    Bitmap image; public PageEdit Edit; RectangleF frame; PointF start; bool dragging; int edge;
    public CropCanvas(){DoubleBuffered=true;BackColor=Color.FromArgb(44,56,70);Dock=DockStyle.Fill;Cursor=Cursors.Cross;}
    public void SetImage(Bitmap b){if(image!=null)image.Dispose();image=b;Invalidate();}
    protected override void Dispose(bool d){if(d&&image!=null)image.Dispose();base.Dispose(d);}
    RectangleF Selection(){return new RectangleF(frame.X+(float)Edit.crop[0]*frame.Width,frame.Y+(float)Edit.crop[1]*frame.Height,(float)(Edit.crop[2]-Edit.crop[0])*frame.Width,(float)(Edit.crop[3]-Edit.crop[1])*frame.Height);}
    protected override void OnPaint(PaintEventArgs e){
        base.OnPaint(e);if(image==null||Edit==null)return;
        using(var b=new Bitmap(image)){
            if(Edit.rotation==90)b.RotateFlip(RotateFlipType.Rotate90FlipNone);
            if(Edit.rotation==180)b.RotateFlip(RotateFlipType.Rotate180FlipNone);
            if(Edit.rotation==270)b.RotateFlip(RotateFlipType.Rotate270FlipNone);
            float scale=Math.Min((Width-24f)/b.Width,(Height-24f)/b.Height);if(scale<=0)return;
            frame=new RectangleF((Width-b.Width*scale)/2,(Height-b.Height*scale)/2,b.Width*scale,b.Height*scale);
            e.Graphics.DrawImage(b,frame);
            var sel=Selection();using(var shade=new SolidBrush(Color.FromArgb(150,0,0,0)))using(var region=new Region(frame)){
                region.Exclude(sel);e.Graphics.FillRegion(shade,region);
            }
            using(var pen=new Pen(Color.DeepSkyBlue,2))e.Graphics.DrawRectangle(pen,sel.X,sel.Y,sel.Width,sel.Height);
            foreach(var p in new[]{new PointF(sel.Left,sel.Top),new PointF(sel.Right,sel.Top),new PointF(sel.Left,sel.Bottom),new PointF(sel.Right,sel.Bottom)})
                e.Graphics.FillRectangle(Brushes.White,p.X-4,p.Y-4,8,8);
        }
    }
    PointF Norm(Point p){return new PointF(Math.Max(0,Math.Min(1,(p.X-frame.X)/frame.Width)),Math.Max(0,Math.Min(1,(p.Y-frame.Y)/frame.Height)));}
    protected override void OnMouseDown(MouseEventArgs e){
        base.OnMouseDown(e);if(e.Button!=MouseButtons.Left||image==null||Edit==null||frame.Width<=0||!frame.Contains(e.Location))return;
        start=Norm(e.Location);edge=0;var s=Selection();
        if(Math.Abs(e.X-s.Left)<10)edge|=1;if(Math.Abs(e.X-s.Right)<10)edge|=2;
        if(Math.Abs(e.Y-s.Top)<10)edge|=4;if(Math.Abs(e.Y-s.Bottom)<10)edge|=8;
        dragging=true;Capture=true;
    }
    protected override void OnMouseMove(MouseEventArgs e){
        base.OnMouseMove(e);if(!dragging)return;var p=Norm(e.Location);var r=(double[])Edit.crop.Clone();
        if(edge==0){r=new double[]{Math.Min(start.X,p.X),Math.Min(start.Y,p.Y),Math.Max(start.X,p.X),Math.Max(start.Y,p.Y)};}
        else {if((edge&1)!=0)r[0]=p.X;if((edge&2)!=0)r[2]=p.X;if((edge&4)!=0)r[1]=p.Y;if((edge&8)!=0)r[3]=p.Y;}
        if(r[2]-r[0]>=.02&&r[3]-r[1]>=.02){Edit.crop=r;Invalidate();}
    }
    protected override void OnMouseUp(MouseEventArgs e){base.OnMouseUp(e);dragging=false;Capture=false;}
}
class CropReview : Form
{
    readonly string src,work; readonly CropCanvas canvas=new CropCanvas();
    readonly NumericUpDown jump=new NumericUpDown{Minimum=1,Maximum=1,Width=72};
    readonly Label info=AdvancedFlow.Label("Sayfa yükleniyor…");
    readonly Button approve=AdvancedFlow.Button("Onayla ve kaydet"),prev=AdvancedFlow.Button("← Önceki"),next=AdvancedFlow.Button("Sonraki →");
    readonly FlowLayoutPanel top=new FlowLayoutPanel{Dock=DockStyle.Top,Height=46},bottom=new FlowLayoutPanel{Dock=DockStyle.Bottom,Height=108,WrapContents=true,AutoScroll=true,Padding=new Padding(4)};
    PageEdit[] edits; int index; bool loading,ignore;
    public CropReview(string s,string w,string name,bool full){
        src=s;work=w;Text="Kırpma önizleme · "+name;Font=new Font("Segoe UI",10);AutoScaleMode=AutoScaleMode.Font;WindowState=FormWindowState.Maximized;StartPosition=FormStartPosition.CenterParent;
        Controls.Add(canvas);Controls.Add(top);Controls.Add(bottom);
        top.Controls.Add(prev);top.Controls.Add(jump);top.Controls.Add(next);top.Controls.Add(info);
        prev.Click+=async(a,b)=>await LoadPage(index-1);next.Click+=async(a,b)=>await LoadPage(index+1);
        jump.ValueChanged+=async(a,b)=>{if(!ignore)await LoadPage((int)jump.Value-1);};
        AddButton("↶ 90°",()=>Rotate(270));AddButton("↷ 90°",()=>Rotate(90));
        AddButton("Kırpmayı tümüne uygula",()=>Apply(0));AddButton("Tek sayfalara",()=>Apply(1));AddButton("Çift sayfalara",()=>Apply(2));
        AddButton("Sayfayı sıfırla",()=>{if(edits!=null){edits[index]=new PageEdit();ShowEdit();}});
        AddButton("Tümünü sıfırla",()=>{if(edits!=null&&MessageBox.Show(this,"Tüm kırpma ve dönüşler sıfırlansın mı?","Sıfırla",MessageBoxButtons.YesNo)==DialogResult.Yes){for(int i=0;i<edits.Length;i++)edits[i]=new PageEdit();ShowEdit();}});
        bottom.Controls.Add(approve);approve.BackColor=Color.FromArgb(180,225,235);approve.Enabled=false;
        approve.Click+=(a,b)=>{DialogResult=DialogResult.OK;Close();};
        AddButton("Dosyayı atla",()=>{DialogResult=DialogResult.Cancel;Close();});
        bottom.Controls.Add(AdvancedFlow.Label(full?"Sürükle: kalacak alan · Koyu alan atılır · Sonuç A4 + kapak":"Sürükle: kalacak alan · Koyu alan görünmez"));
        Shown+=async(a,b)=>await LoadPage(0);
        FormClosing+=(a,b)=>{if(loading)b.Cancel=true;};
    }
    void AddButton(string s,Action a){var b=AdvancedFlow.Button(s);b.Click+=(x,y)=>{if(!loading)a();};bottom.Controls.Add(b);}
    void Rotate(int add){if(edits==null)return;var e=edits[index];e.rotation=(e.rotation+add)%360;e.crop=new double[]{0,0,1,1};ShowEdit();}
    void Apply(int parity){if(edits==null)return;var c=(double[])edits[index].crop.Clone();for(int i=0;i<edits.Length;i++)if(parity==0||(i+1)%2==parity%2)edits[i].crop=(double[])c.Clone();ShowEdit();}
    void ShowEdit(){canvas.Edit=edits[index];canvas.Invalidate();info.Text=(index+1)+" / "+edits.Length+" · "+edits[index].rotation+"°";}
    async Task LoadPage(int i){
        if(loading||i<0||(edits!=null&&i>=edits.Length))return;
        loading=true;top.Enabled=false;bottom.Enabled=false;info.Text="Yükleniyor…";
        string img=Path.Combine(work,"preview-"+Guid.NewGuid().ToString("N")+".png");
        try{
            string result=await AdvancedFlow.Call("preview "+AdvancedFlow.Q(src)+" "+i+" "+AdvancedFlow.Q(img),null);
            int n=Int32.Parse(result.Split(' ').Last(),CultureInfo.InvariantCulture);
            if(edits==null){edits=Enumerable.Range(0,n).Select(x=>new PageEdit()).ToArray();jump.Maximum=n;}
            using(var loaded=new Bitmap(img))canvas.SetImage(new Bitmap(loaded));
            index=i;ignore=true;jump.Value=i+1;ignore=false;ShowEdit();approve.Enabled=true;
        }catch(Exception e){MessageBox.Show(this,e.Message,"Önizleme hatası");if(edits==null)approve.Enabled=false;}
        finally{loading=false;top.Enabled=true;bottom.Enabled=true;prev.Enabled=index>0;next.Enabled=edits!=null&&index<edits.Length-1;if(File.Exists(img))File.Delete(img);}
    }
    public PageEdit[] Edits(){return edits;}
}
