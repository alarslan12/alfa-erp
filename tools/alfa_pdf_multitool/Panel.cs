using System;
using System.Drawing;
using System.Windows.Forms;
using System.IO;
using System.Text;
using System.Diagnostics;
using System.Linq;
class PanelApp:Form {
 string[] ids={"PDF","JPEG","Q85","QR"},labels={"Görsel → PDF","PDF → JPEG","Q85 baskı","QR son sayfa"};
 string[] notes={"JPG, PNG, WebP, BMP, TIFF  •  Her görsel ayrı dikey A4 PDF olur.","Her PDF için ayrı klasör  •  Tüm sayfalar 300 ppi, JPEG 95","300 ppi  •  JPEG 85  •  Metinler görüntüye dönüşür.","Son yüz çift olur. Yer yoksa bir not sayfası ve QR sayfası eklenir."};
 Button[] cards=new Button[4]; Button go,files,folder,show;
 Label hint,path,now; ListBox log; ProgressBar bar;
 string[] input={}; string output,job; int mode; Process proc;
 Color navy=Color.FromArgb(21,45,72),blue=Color.FromArgb(13,99,149);
 T Make<T>(string text,int x,int y,int w,int h) where T:Control,new(){
  T c=new T(); c.Text=text;c.SetBounds(x,y,w,h);c.ForeColor=navy;Controls.Add(c);return c;
 }
 Button Btn(string t,int x,int y,int w,int h){
  var b=Make<Button>(t,x,y,w,h);b.FlatStyle=FlatStyle.Flat;b.FlatAppearance.BorderSize=0;
  b.BackColor=Color.White;b.Cursor=Cursors.Hand;b.Font=new Font(Font,FontStyle.Bold);return b;
 }
 void Change(int i){
  mode=i;hint.Text=notes[i];
  for(int j=0;j<4;j++){cards[j].BackColor=i==j?blue:Color.White;cards[j].ForeColor=i==j?Color.White:navy;}
  if(input.Length>0){input=new string[0];path.Text="Dosya veya klasör seçin";}
  go.Enabled=false;
 }
 void Choose(string[] paths){
  if(proc!=null||paths.Length==0)return;
  input=paths;path.Text=paths.Length==1?paths[0]:paths.Length+" dosya seçildi";
  go.Enabled=true;now.Text="Hazır";bar.Value=0;
 }
 void Event(string s){
  if(String.IsNullOrWhiteSpace(s))return;
  if(s.StartsWith("#")||s.StartsWith("@")){
   var parts=s.Substring(1).Split(new[]{' '},2);
   var n=parts[0].Split('/');
   bar.Value=Math.Min(100,100*int.Parse(n[0])/Math.Max(1,int.Parse(n[1])));
   if(s.StartsWith("#")){now.Text=parts.Last().Trim();log.Items.Add("İşleniyor   "+now.Text);log.TopIndex=log.Items.Count-1;}
   else now.Text="Sayfa   "+parts[0];
  }else{log.Items.Add(s);log.TopIndex=log.Items.Count-1;now.Text=s;}
 }
 void StartJob(){
  if(proc!=null){File.WriteAllText(job+".stop","");go.Enabled=false;now.Text="Durduruluyor…";return;}
  try{
   var root=Directory.Exists(input[0])?input[0]:Path.GetDirectoryName(input[0]);
   output=Path.Combine(root,"ALFA_Cikti",ids[mode]);
   job=Path.GetTempFileName();
   File.WriteAllLines(job,new[]{ids[mode],output,job+".stop"}.Concat(input),Encoding.UTF8);
   var p=new Process();p.StartInfo=new ProcessStartInfo(Path.Combine(Application.StartupPath,@"runtime\python.exe"),"-B work.py \""+job+"\"");
   var a=p.StartInfo;a.WorkingDirectory=Application.StartupPath;a.UseShellExecute=false;a.CreateNoWindow=true;
   a.RedirectStandardOutput=a.RedirectStandardError=true;a.StandardOutputEncoding=a.StandardErrorEncoding=Encoding.UTF8;
   p.Start();proc=p;
   log.Items.Clear();go.Text="Durdur";files.Enabled=folder.Enabled=show.Enabled=false;
   foreach(var c in cards)c.Enabled=false;
   var task=System.Threading.Tasks.Task.Run(async ()=>{
    var err=p.StandardError.ReadToEndAsync();string line;
    while((line=await p.StandardOutput.ReadLineAsync())!=null)BeginInvoke(new Action<string>(Event),line);
    p.WaitForExit();string error=await err;
    BeginInvoke(new Action(()=>{
     if(error.Length>0)Event(error.Trim().Split('\n').Last());
     if(p.ExitCode==0&&!File.Exists(job+".stop"))bar.Value=100;
     proc=null;p.Dispose();go.Text="Başlat";go.Enabled=files.Enabled=folder.Enabled=true;
     show.Enabled=Directory.Exists(output);foreach(var c in cards)c.Enabled=true;
     File.Delete(job);File.Delete(job+".stop");
    }));
   });
  }catch(Exception ex){MessageBox.Show(ex.Message);}
 }
 public PanelApp(){
  Text="ALFA PDF Multi-Tool   •   0.1.0";Font=new Font("Segoe UI",10);BackColor=Color.FromArgb(239,244,249);
  ClientSize=new Size(640,429);FormBorderStyle=FormBorderStyle.FixedSingle;MaximizeBox=false;StartPosition=FormStartPosition.CenterScreen;
  var title=Make<Label>("ALFA   /   PDF Araçları",20,13,415,36);title.Font=new Font("Segoe UI",16,FontStyle.Bold);
  Make<Label>("YEREL    •    v0.1.0",485,21,145,25);
  for(int i=0;i<4;i++){int j=i;cards[i]=Btn(labels[i],20+i*152,59,144,47);cards[i].Click+=(s,e)=>Change(j);}
  hint=Make<Label>("",20,116,605,26);
  files=Btn("Dosya seç",20,149,132,36);folder=Btn("Klasör seç",162,149,132,36);
  show=Btn("Çıktıları aç",450,149,170,36);show.Enabled=false;
  show.Click+=(s,e)=>{if(Directory.Exists(output))Process.Start("explorer.exe","\""+output+"\"");};
  files.Click+=(s,e)=>{using(var d=new OpenFileDialog()){d.Multiselect=true;d.Filter=mode==0?"Görseller|*.jpg;*.jpeg;*.png;*.webp;*.bmp;*.tif;*.tiff":"PDF|*.pdf";if(d.ShowDialog()==DialogResult.OK)Choose(d.FileNames);}};
  folder.Click+=(s,e)=>{using(var d=new FolderBrowserDialog()){d.Description="Alt klasörler dahil kaynak klasörü seçin";if(d.ShowDialog()==DialogResult.OK)Choose(new[]{d.SelectedPath});}};
  path=Make<Label>("Dosya veya klasör seçin",20,194,600,26);path.AutoEllipsis=true;
  log=Make<ListBox>("",20,222,600,108);log.BorderStyle=BorderStyle.None;log.HorizontalScrollbar=true;
  log.Items.Add("Dosyaları buraya sürükleyebilirsiniz.");log.Items.Add("Sonuçlar kaynak klasöründeki ALFA_Cikti içine kaydedilir.");
  now=Make<Label>("Kaynaklar korunur. Mevcut çıktılar atlanır.",20,347,452,30);now.AutoEllipsis=true;
  bar=Make<ProgressBar>("",20,381,445,12);go=Btn("Başlat",480,346,140,52);go.BackColor=navy;go.ForeColor=Color.White;go.EnabledChanged+=(s,e)=>go.BackColor=go.Enabled?navy:Color.White;go.Click+=(s,e)=>StartJob();
  AllowDrop=true;DragEnter+=(s,e)=>{if(e.Data.GetDataPresent(DataFormats.FileDrop))e.Effect=DragDropEffects.Copy;};
  DragDrop+=(s,e)=>Choose((string[])e.Data.GetData(DataFormats.FileDrop));
  FormClosing+=(s,e)=>{if(proc!=null){e.Cancel=true;MessageBox.Show("Önce işlemi durdurun.");}};
  Change(2);
 }
 [STAThread] static void Main(string[] args){Application.EnableVisualStyles();var win=new PanelApp();
 if(args.Length==1&&args[0]=="--check"){win.Show();Application.DoEvents();using(var b=new Bitmap(win.Width,win.Height)){win.DrawToBitmap(b,win.ClientRectangle);b.Save("panel.png");}win.Close();return;}
 if(args.Length==2 && args[0]=="--test"){win.Shown+=(s,e)=>{win.Choose(new[]{args[1]});win.StartJob();var timer=new Timer();timer.Interval=300;timer.Tick+=(t,z)=>{if(win.proc==null){File.WriteAllLines("test.log",win.log.Items.Cast<string>());win.Close();}};timer.Start();};} Application.Run(win);}
}

