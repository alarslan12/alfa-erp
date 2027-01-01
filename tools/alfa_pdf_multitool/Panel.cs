using System;
using System.Drawing;
using System.Windows.Forms;
using System.IO;
using System.Text;
using System.Diagnostics;
using System.Linq;
using System.Threading.Tasks;
using System.Reflection;

[assembly: AssemblyTitle("ALFA PDF Multi-Tool")]
[assembly: AssemblyProduct("ALFA PDF Multi-Tool")]
[assembly: AssemblyCompany("ALFA Copy Center")]
[assembly: AssemblyFileVersion("0.3.3.0")]
[assembly: AssemblyVersion("0.3.3.0")]
[assembly: System.Runtime.Versioning.TargetFramework(".NETFramework,Version=v4.7.2", FrameworkDisplayName=".NET Framework 4.7.2")]

class PanelApp : Form
{
    const string Version = "0.3.3";
    static readonly Color Navy = Color.FromArgb(18, 36, 60);
    static readonly Color Blue = Color.FromArgb(21, 91, 151);
    static readonly Color Ink = Color.FromArgb(25, 44, 66);
    static readonly Color Muted = Color.FromArgb(66, 85, 108);
    static readonly Color Edge = Color.FromArgb(185, 200, 214);
    static readonly Color Paper = Color.FromArgb(245, 248, 251);
    static readonly Color White = Color.White;

    readonly string[] ids = {"COVER", "READY", "SPLIT", "OPT", "FULL"};
    readonly string[] labels = {"Kitap Kapak Takıcı", "Q85 + QR", "PDF Bölücü", "Genel Optimizasyon (Deneysel)", "Full Course Optimization"};
    readonly string[] subs = {"Numaraya göre ekle / değiştir", "A4 · 300 ppi · Baskıya hazır", "En fazla 84 sayfa", "OCR · Vektör · Netleştirme", "OCR · Crop · A4 · QR · Kapak"};
    readonly string[] notes = {
        "Hedef kitapları ve aşağıdaki kapak işlemini seçin. Başlat ile kaynak kapak klasörünü belirleyin.",
        "Kaynak OCR ve hedef baskı klasörünü seçin. Yeni/eksik kitaplar aktarılır, hazır kitaplar atlanır.",
        "PDF'ler en fazla 84 sayfalık parçalar halinde kendi isimli klasörlerine ayrılır.",
        "Yerel, deneysel OCR + vektörleştirme ve tarama görüntüsü iyileştirme.",
        "OCR → kırpma onayı → A4 → Q85 + QR → kapak ve Excel adı. Sonuç masaüstünde."
    };
    readonly Button[] cards = new Button[5];
    Button go, files, folder, show;
    Label hint, path, now, progressText;
    ListBox log;
    ProgressBar bar;
    PictureBox mark;
    TableLayoutPanel coverOptions;
    RadioButton coverReplace, coverAdd;
    CheckBox coverInplace;
    ToolTip tips = new ToolTip();
    string[] input = new string[0];
    string output, job;
    string readySource, readyTarget;
    string ReadyPrefs { get { return Path.Combine(Application.StartupPath,"ready-folders.cfg"); } }
    int mode, fileIndex, fileCount;
    Process proc;
    bool stopping;
    TableLayoutPanel root;

    static Font Ui(float size, bool bold = false) {
        return new Font("Segoe UI", size, bold ? FontStyle.Bold : FontStyle.Regular, GraphicsUnit.Point);
    }
    static Label TextLabel(string text, float size, Color color, bool bold = false) {
        return new Label { Text = text, Font = Ui(size, bold), ForeColor = color,
            Dock = DockStyle.Fill, TextAlign = ContentAlignment.MiddleLeft, Margin = Padding.Empty,
            AutoSize = false, AutoEllipsis = true, UseCompatibleTextRendering = false };
    }
    static TableLayoutPanel Grid(int cols, int rows) {
        var table = new TableLayoutPanel { Dock = DockStyle.Fill, ColumnCount = cols, RowCount = rows,
            AutoSize = false, GrowStyle = TableLayoutPanelGrowStyle.FixedSize,
            Margin = Padding.Empty, Padding = Padding.Empty, BackColor = Color.Transparent };
        // Implicit AutoSize rows can extend past the allotted parent height on high DPI.
        if (rows == 1) table.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
        if (cols == 1) table.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
        return table;
    }
    static Button ButtonStyle(string text, bool primary = false) {
        var b = new Button {
            Text = text, Dock = DockStyle.Fill, Margin = new Padding(0, 0, 8, 0),
            Font = Ui(10.5f, true), FlatStyle = FlatStyle.Flat, Cursor = Cursors.Hand,
            BackColor = primary ? Blue : White, ForeColor = primary ? White : Ink,
            UseVisualStyleBackColor = false, UseCompatibleTextRendering = false
        };
        b.FlatAppearance.BorderSize = 1;
        b.FlatAppearance.BorderColor = primary ? Blue : Edge;
        b.FlatAppearance.MouseOverBackColor = primary ? Color.FromArgb(14, 72, 124) : Color.FromArgb(229, 238, 247);
        b.FlatAppearance.MouseDownBackColor = primary ? Navy : Color.FromArgb(216, 229, 243);
        return b;
    }
    void UpdateCards() {
        for (int j = 0; j < cards.Length; j++) {
            var c = cards[j]; bool selected = j == mode;
            c.Text = (selected ? "✓ " : "") + labels[j] + "\r\n" + subs[j];
            c.BackColor = selected ? Blue : White; c.ForeColor = selected ? White : Ink;
            c.FlatAppearance.BorderColor = selected ? Blue : Edge;
            c.FlatAppearance.BorderSize = selected ? 2 : 1;
            c.FlatAppearance.MouseOverBackColor = selected ? Color.FromArgb(14,72,124) : Color.FromArgb(229,238,247);
            c.FlatAppearance.MouseDownBackColor = selected ? Navy : Color.FromArgb(216,229,243);
        }
    }
    void SetProgress(int value) {
        bar.Value = Math.Max(0, Math.Min(100, value)); progressText.Text = "%" + bar.Value;
    }
    void ResetSelection() {
        input = new string[0]; path.Text = "Dosya veya klasör seçin";
        tips.SetToolTip(path, path.Text); go.Enabled = false; output = null; show.Enabled = false; SetProgress(0);
        now.Text = "Kaynak bekleniyor";
    }
    void Change(int i) {
        if (proc != null) return;
        mode = i; hint.Text = notes[i]; tips.SetToolTip(hint, notes[i]); UpdateCards(); ResetSelection();
        coverOptions.Visible=ids[mode]=="COVER"; ApplyLayoutRows();
        files.Text=ids[mode]=="READY"?"Kaynak klasör":"Dosya seç";
        folder.Text=ids[mode]=="READY"?"Hedef klasör":"Klasör seç";
        if(ids[mode]=="READY"){
            if(Directory.Exists(readySource))input=new[]{readySource};
            UpdateReadyPaths();
        }
    }
    void Choose(string[] paths) {
        if (proc != null || paths == null || paths.Length == 0) return;
        input = paths.Where(p => File.Exists(p) || Directory.Exists(p)).ToArray();
        if (input.Length == 0) { ResetSelection(); return; }
        path.Text = input.Length == 1 ? input[0] : input.Length + " kaynak seçildi";
        tips.SetToolTip(path, string.Join(Environment.NewLine, input));
        go.Enabled = true; output = null; show.Enabled = false; now.Text = "Hazır"; SetProgress(0);
        if(ids[mode]=="READY"){
            if(input.Length==1&&Directory.Exists(input[0])){readySource=input[0];SaveReadyPrefs();}
            UpdateReadyPaths();
        }
    }
    void SaveReadyPrefs() {
        try { File.WriteAllLines(ReadyPrefs,new[]{readySource??"",readyTarget??""},Encoding.UTF8); } catch {}
    }
    void LoadReadyPrefs() {
        try { var p=File.ReadAllLines(ReadyPrefs,Encoding.UTF8);if(p.Length>=2){readySource=p[0];readyTarget=p[1];} } catch {}
    }
    void UpdateReadyPaths() {
        string source=input.Length==0?"Seçin":input.Length==1?input[0]:input.Length+" PDF";
        string target=Directory.Exists(readyTarget)?readyTarget:"Seçin";
        path.Text="Kaynak: "+source+"\r\nHedef: "+target;
        tips.SetToolTip(path,path.Text);
        output=Directory.Exists(readyTarget)?readyTarget:null;
        show.Enabled=output!=null;go.Enabled=input.Length>0&&output!=null;
        now.Text=go.Enabled?"Senkronizasyona hazır":"Kaynak ve hedef klasör seçin";
    }
    void AppendLog(string s) {
        log.Items.Add(s); log.TopIndex = log.Items.Count - 1;
    }
    void Event(string s) {
        if (String.IsNullOrWhiteSpace(s)) return;
        if (s.StartsWith("#") || s.StartsWith("@")) {
            var parts = s.Substring(1).Split(new[] {' '}, 2);
            var numbers = parts[0].Split('/');
            int a, b;
            if (numbers.Length == 2 && int.TryParse(numbers[0], out a) && int.TryParse(numbers[1], out b) && b > 0) {
                if (s.StartsWith("#")) {
                    fileIndex = a; fileCount = b;
                    SetProgress((int)(100.0 * a / b));
                    now.Text = "Dosya " + (a + 1) + "/" + b + " · " + (parts.Length > 1 ? parts[1].Trim() : "");
                    AppendLog("İşleniyor · " + (parts.Length > 1 ? parts[1].Trim() : now.Text));
                } else {
                    SetProgress((int)(100.0 * (fileIndex + (double)a / b) / Math.Max(1, fileCount)));
                    now.Text = "Dosya " + (fileIndex + 1) + "/" + fileCount + " · Sayfa " + a + "/" + b;
                }
                if (stopping) now.Text = "Durduruluyor…";
                return;
            }
        }
        AppendLog(s); now.Text = stopping ? "Durduruluyor…" : s;
    }
    void Busy(bool active) {
        files.Enabled = folder.Enabled = !active;
        coverOptions.Enabled = !active;
        foreach (var card in cards) card.Enabled = !active;
        go.Text = active ? "Durdur" : "Başlat";
        go.Enabled = active || input.Length > 0;
        show.Enabled = !active && output != null && Directory.Exists(output);
        UpdateCards();
    }
    void CleanJob() {
        if (job == null) return;
        try { File.Delete(job); File.Delete(job + ".stop"); } catch (IOException) {}
        catch (UnauthorizedAccessException) {}
        job = null;
    }
    void Finish(Process p, int exit, string error) {
        bool cancelled = stopping;
        if (!String.IsNullOrWhiteSpace(error)) Event(error.Trim().Split('\n').Last().Trim());
        if (cancelled) now.Text = "Durduruldu";
        else if (exit != 0) { now.Text = "İşlem tamamlandı — hata olan dosyaları kontrol edin."; }
        else { SetProgress(100); if (!now.Text.StartsWith("Bitti")) now.Text = "Tamamlandı"; }
        proc = null; stopping = false; p.Dispose(); CleanJob(); Busy(false);
    }
    internal static string DesktopOutput(string name) {
        string root=Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory);
        string stem=Path.Combine(root,name+" "+DateTime.Now.ToString("yyyy-MM-dd HH-mm-ss"));
        string p=stem;int n=1;while(Directory.Exists(p)||File.Exists(p))p=stem+" ("+(++n)+")";
        return p;
    }
    // The choices live on the main panel; a job never depends on a hidden modal.
    string CoverJobMode() {
        return "COVER" + (coverReplace.Checked ? "_REPLACE" : "") + (coverInplace.Checked ? "_INPLACE" : "");
    }
    int Px(int logical) { return Math.Max(1,(int)Math.Round(logical * DeviceDpi / 96.0)); }
    void ApplyLayoutRows() {
        if(root==null || root.RowStyles.Count!=7)return;
        bool cover=ids[mode]=="COVER";
        // Set all fixed row heights from the current DPI once, rather than scaling
        // nested table heights repeatedly. Give the remaining height to the log.
        int[] normal={76,120,40,88,46,0,76};
        int[] compact={66,96,34,76,42,0,68};
        int normalFixed=normal.Where((v,i)=>i!=5&&(i!=4||cover)).Sum();
        int[] use=ClientSize.Height>=Px(normalFixed+100)?normal:compact;
        int available=ClientSize.Height;
        root.SuspendLayout();
        for(int i=0;i<7;i++) {
            if(i==5)continue;
            int height=(i==4&&!cover)?0:Px(use[i]);
            if(Math.Abs(root.RowStyles[i].Height-height)>.1f)root.RowStyles[i].Height=height;
        }
        // On unusually small working areas, keep the bottom controls reachable
        // by scrolling instead of letting fixed-size rows run outside the window.
        int fixedHeight=Enumerable.Range(0,7).Where(i=>i!=5).Sum(i=>(int)root.RowStyles[i].Height);
        root.AutoScrollMinSize=available<fixedHeight+Px(55)?new Size(0,fixedHeight+Px(55)):Size.Empty;
        root.ResumeLayout(true);
    }
    void FitToWorkArea() {
        if(WindowState!=FormWindowState.Normal)return;
        Rectangle area=Screen.FromControl(this).WorkingArea;
        MinimumSize=new Size(Math.Min(Px(688),area.Width),Math.Min(Px(490),area.Height));
        Size=new Size(Math.Min(Width,area.Width),Math.Min(Height,area.Height));
        Location=new Point(Math.Max(area.Left,Math.Min(Left,area.Right-Width)),
            Math.Max(area.Top,Math.Min(Top,area.Bottom-Height)));
        ApplyLayoutRows();
    }
    void StartJob() {
        if (proc != null) {
            try { File.WriteAllText(job + ".stop", ""); stopping = true; go.Enabled = false; now.Text = "Durduruluyor…"; }
            catch (Exception ex) { MessageBox.Show(this, ex.Message, "Durdurma hatası"); }
            return;
        }
        if (input.Length == 0) return;
        if(ids[mode]=="READY"&&!Directory.Exists(readyTarget))return;
        if (ids[mode]=="OPT" || ids[mode]=="FULL") { AdvancedFlow.Open(this, ids[mode], input); return; }
        string[] args = input;
        string jobMode=ids[mode];bool inplace=false;
        if (ids[mode]=="COVER") {
            inplace=coverInplace.Checked;
            jobMode=CoverJobMode();
            using(var d=new FolderBrowserDialog()) {
                d.Description="KAYNAK: Kapak PDF/JPG/JPEG/PNG klasörünü seçin";
                string defaultPath=Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.DesktopDirectory),"KAPAKLAR");
                if(Directory.Exists(defaultPath))d.SelectedPath=defaultPath;
                if(d.ShowDialog(this)!=DialogResult.OK)return;
                args=new[]{d.SelectedPath}.Concat(input).ToArray();
            }
            if(inplace && MessageBox.Show(this,"Eşleşen hedef kitaplar doğrudan güncellenecek. Eski dosyalar ayrıca yedeklenmez. Devam edilsin mi?","Yerinde kapak güncelleme",MessageBoxButtons.YesNo,MessageBoxIcon.Warning,MessageBoxDefaultButton.Button2)!=DialogResult.Yes)return;
        }
        Process p = null;
        try {
            string baseDir = Directory.Exists(input[0]) ? input[0] : Path.GetDirectoryName(input[0]);
            output = ids[mode]=="READY"?readyTarget:ids[mode]=="SPLIT"||inplace?baseDir:DesktopOutput("ALFA Kapaklı Kitaplar");
            job = Path.GetTempFileName();
            File.WriteAllLines(job, new[] { jobMode, output, job + ".stop" }.Concat(args), Encoding.UTF8);
            p = new Process();
            p.StartInfo = new ProcessStartInfo(Path.Combine(Application.StartupPath, @"runtime\python.exe"),
                "-B work.py \"" + job + "\"");
            var a = p.StartInfo;
            a.WorkingDirectory = Application.StartupPath; a.UseShellExecute = false; a.CreateNoWindow = true;
            a.RedirectStandardOutput = a.RedirectStandardError = true;
            a.StandardOutputEncoding = a.StandardErrorEncoding = Encoding.UTF8;
            p.Start(); proc = p; stopping = false; fileIndex = fileCount = 0;
            log.Items.Clear(); SetProgress(0); now.Text = "İşlem başlatılıyor…"; Busy(true);
            var active = p;
            Task.Run(async () => {
                int exit = 1; string error = "";
                try {
                    var err = active.StandardError.ReadToEndAsync(); string line;
                    while ((line = await active.StandardOutput.ReadLineAsync()) != null)
                        BeginInvoke(new Action<string>(Event), line);
                    active.WaitForExit(); exit = active.ExitCode; error = await err;
                } catch (Exception ex) { error = ex.Message; }
                if (!IsDisposed) BeginInvoke(new Action(() => Finish(active, exit, error)));
            });
        } catch (Exception ex) {
            if (p != null && proc == null) p.Dispose();
            CleanJob(); proc = null; stopping = false; Busy(false);
            now.Text = "Başlatılamadı"; AppendLog("Hata · " + ex.Message);
            MessageBox.Show(this, ex.Message, "Başlatma hatası", MessageBoxButtons.OK, MessageBoxIcon.Warning);
        }
    }
    void EnableDrop(Control c) {
        c.AllowDrop = true;
        c.DragEnter += (s,e) => { e.Effect = proc == null && e.Data.GetDataPresent(DataFormats.FileDrop) ? DragDropEffects.Copy : DragDropEffects.None; };
        c.DragDrop += (s,e) => { if (e.Data.GetDataPresent(DataFormats.FileDrop)) Choose((string[])e.Data.GetData(DataFormats.FileDrop)); };
        foreach (Control child in c.Controls) EnableDrop(child);
    }
    public PanelApp() {
        SuspendLayout();
        Text = "ALFA PDF Multi-Tool v" + Version; Font = Ui(10);
        BackColor = Paper; ForeColor = Ink; StartPosition = FormStartPosition.CenterScreen;
        AutoScaleDimensions = new SizeF(96F, 96F); AutoScaleMode = AutoScaleMode.Dpi;
        ClientSize = new Size(860, 650); MinimumSize = new Size(688, 490);
        Icon = System.Drawing.Icon.ExtractAssociatedIcon(Application.ExecutablePath);

        root = Grid(1, 7); root.BackColor = Paper; root.AutoScroll=true;
        // Explicit fixed rows and one flexible log row.
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, 76));
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, 120));
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, 40));
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, 88));
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, 0));
        root.RowStyles.Add(new RowStyle(SizeType.Percent, 100));
        root.RowStyles.Add(new RowStyle(SizeType.Absolute, 76));
        Controls.Add(root);

        var header = Grid(3, 1); header.BackColor = Navy; header.Padding = new Padding(18, 6, 16, 6);
        header.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 62));
        header.ColumnStyles.Add(new ColumnStyle(SizeType.Percent, 100));
        header.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute, 86));
        mark = new PictureBox { Dock = DockStyle.Fill, Margin = new Padding(0,0,10,0),
            SizeMode = PictureBoxSizeMode.Zoom, Image = LoadMark() };
        header.Controls.Add(mark, 0, 0);
        var wordmark = Grid(1, 2);
        wordmark.RowStyles.Add(new RowStyle(SizeType.Percent, 57));
        wordmark.RowStyles.Add(new RowStyle(SizeType.Percent, 43));
        wordmark.Controls.Add(TextLabel("ALFA PDF Multi-Tool", 18, White, true),0,0);
        wordmark.Controls.Add(TextLabel("ALFA COPY CENTER  /  PDF araçları", 10, Color.FromArgb(203,223,240)),0,1);
        header.Controls.Add(wordmark,1,0);
        var ver = TextLabel("v" + Version, 10, White, true);
        ver.TextAlign = ContentAlignment.MiddleRight;
        header.Controls.Add(ver,2,0); root.Controls.Add(header,0,0);

        var tools = Grid(6,2); tools.Padding = new Padding(18,8,10,4);
        for (int col=0;col<6;col++) tools.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100f/6));
        tools.RowStyles.Add(new RowStyle(SizeType.Percent,50)); tools.RowStyles.Add(new RowStyle(SizeType.Percent,50));
        for (int i = 0; i < cards.Length; i++) {
            int j = i; cards[i] = ButtonStyle(labels[i]);
            cards[i].Font = Ui(10.75f,true); cards[i].Click += (s,e) => Change(j);
            cards[i].AccessibleName = labels[i]; cards[i].Margin=new Padding(0,0,8,4); tools.Controls.Add(cards[i],i<3?i*2:(i-3)*3,i<3?0:1); tools.SetColumnSpan(cards[i],i<3?2:3);
        }
        root.Controls.Add(tools,0,1);
        hint = TextLabel("",10.5f,Muted);
        hint.Margin = new Padding(18,0,18,0); root.Controls.Add(hint,0,2);

        var source = Grid(1,2); source.Padding = new Padding(18,2,18,4);
        source.RowStyles.Add(new RowStyle(SizeType.Absolute,34)); source.RowStyles.Add(new RowStyle(SizeType.Percent,100));
        var actions = Grid(4,1); actions.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,132));
        actions.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,132)); actions.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100));
        actions.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,146));
        files = ButtonStyle("Dosya seç"); folder = ButtonStyle("Klasör seç"); show = ButtonStyle("Çıktıları aç");
        show.Margin = Padding.Empty; show.Enabled = false;
        actions.Controls.Add(files,0,0); actions.Controls.Add(folder,1,0); actions.Controls.Add(show,3,0);
        show.Click += (s,e) => { try { if (Directory.Exists(output)) Process.Start("explorer.exe", "\"" + output + "\""); }
            catch (Exception ex) { MessageBox.Show(this, ex.Message, "Çıktılar açılamadı"); } };
        files.Click += (s,e) => {
            if(ids[mode]=="READY"){
                using(var d=new FolderBrowserDialog()){
                    d.Description="KAYNAK: Orijinal OCR kitap klasörünü seçin";
                    if(Directory.Exists(readySource))d.SelectedPath=readySource;
                    if(d.ShowDialog(this)==DialogResult.OK)Choose(new[]{d.SelectedPath});
                }
                return;
            }
            using (var d = new OpenFileDialog()) {
                d.Title = "Kaynak dosyaları seçin"; d.Multiselect = true;
                d.Filter = "PDF|*.pdf";
                if (d.ShowDialog(this) == DialogResult.OK) Choose(d.FileNames);
            }
        };
        folder.Click += (s,e) => {
            using (var d = new FolderBrowserDialog()) {
                if(ids[mode]=="READY"){
                    d.Description="HEDEF: Kalıcı Q85 + QR + A4 baskı klasörünü seçin";
                    if(Directory.Exists(readyTarget))d.SelectedPath=readyTarget;
                    if(d.ShowDialog(this)==DialogResult.OK){
                        readyTarget=d.SelectedPath;SaveReadyPrefs();UpdateReadyPaths();
                    }
                } else {
                    d.Description = "İşlenecek PDF klasörünü seçin";
                    if (d.ShowDialog(this) == DialogResult.OK) Choose(new[] {d.SelectedPath});
                }
            }
        };
        source.Controls.Add(actions,0,0);
        path = TextLabel("Dosya veya klasör seçin", 10.5f, Ink);
        path.BackColor = White; path.Padding = new Padding(10,0,10,0);
        path.Margin = new Padding(0,4,0,0); source.Controls.Add(path,0,1); root.Controls.Add(source,0,3);

        coverOptions=Grid(3,1);coverOptions.Padding=new Padding(18,3,18,3);
        coverOptions.BackColor=Color.FromArgb(232,240,248);
        coverOptions.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,43));
        coverOptions.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,30));
        coverOptions.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,27));
        coverReplace=new RadioButton{Text="Mevcut kapağı değiştir",Checked=true,Dock=DockStyle.Fill,Margin=Padding.Empty,Font=Ui(10,true)};
        coverAdd=new RadioButton{Text="Yeni kapak ekle",Dock=DockStyle.Fill,Margin=Padding.Empty,Font=Ui(10,true)};
        coverInplace=new CheckBox{Text="Yerinde güncelle",Dock=DockStyle.Fill,Margin=Padding.Empty,Font=Ui(10)};
        tips.SetToolTip(coverReplace,"İlk sayfayı değiştirir; kitap sayfa adedi ve OCR içeriği korunur.");
        tips.SetToolTip(coverAdd,"Mevcut ilk sayfayı koruyarak yeni kapak ekler.");
        tips.SetToolTip(coverInplace,"Açık olduğunda eşleşen hedef kitaplar onayla yerinde güncellenir.");
        coverOptions.Controls.Add(coverReplace,0,0);coverOptions.Controls.Add(coverAdd,1,0);coverOptions.Controls.Add(coverInplace,2,0);
        root.Controls.Add(coverOptions,0,4);coverOptions.Visible=false;

        var activity = Grid(1,2); activity.Padding = new Padding(18,4,18,0);
        activity.RowStyles.Add(new RowStyle(SizeType.Absolute,26)); activity.RowStyles.Add(new RowStyle(SizeType.Percent,100));
        activity.Controls.Add(TextLabel("İşlem günlüğü", 11, Ink, true),0,0);
        log = new ListBox { Dock = DockStyle.Fill, BorderStyle = BorderStyle.FixedSingle, HorizontalScrollbar = true,
            IntegralHeight = false, Font = Ui(10.5f), BackColor = White, ForeColor = Ink, Margin = Padding.Empty };
        log.Items.Add("Dosyaları bu pencereye sürükleyip bırakabilirsiniz.");
        log.Items.Add("Q85 + QR seçilen kalıcı hedefe; diğer araçlar seçilen iş akışına göre yazar.");
        activity.Controls.Add(log,0,1); root.Controls.Add(activity,0,5);

        var footer = Grid(2,1); footer.Padding = new Padding(18,8,18,8);
        footer.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100)); footer.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,160));
        var progress = Grid(2,2); progress.Margin = new Padding(0,0,12,0);
        progress.ColumnStyles.Add(new ColumnStyle(SizeType.Percent,100)); progress.ColumnStyles.Add(new ColumnStyle(SizeType.Absolute,54));
        progress.RowStyles.Add(new RowStyle(SizeType.Percent,50)); progress.RowStyles.Add(new RowStyle(SizeType.Percent,50));
        now = TextLabel("Kaynak bekleniyor",10.5f,Ink,true);
        progress.Controls.Add(now,0,0); progress.SetColumnSpan(now,2);
        bar = new ProgressBar { Dock = DockStyle.Fill, Margin = new Padding(0,3,0,3), Style = ProgressBarStyle.Continuous };
        progress.Controls.Add(bar,0,1);
        progressText = TextLabel("%0",10,Ink,true); progressText.TextAlign = ContentAlignment.MiddleRight;
        progress.Controls.Add(progressText,1,1); footer.Controls.Add(progress,0,0);
        go = ButtonStyle("Başlat",true); go.Margin = Padding.Empty; go.Font = Ui(12,true);
        go.Enabled = false; go.Click += (s,e) => StartJob();
        footer.Controls.Add(go,1,0); root.Controls.Add(footer,0,6);

        EnableDrop(this); LoadReadyPrefs(); Change(1);
        SizeChanged+=(s,e)=>ApplyLayoutRows();
        DpiChanged+=(s,e)=> { if(IsHandleCreated)BeginInvoke(new Action(FitToWorkArea)); };
        FormClosing += (s,e) => {
            if (proc != null) { e.Cancel = true; MessageBox.Show(this, "Önce işlemi durdurun.", "Devam eden işlem"); }
        };
        ResumeLayout(true);
    }
    Image LoadMark() {
        try {
            using (var stream = Assembly.GetExecutingAssembly().GetManifestResourceStream("alfa-mark.png"))
            using (var img = Image.FromStream(stream)) return new Bitmap(img);
        } catch { return Icon == null ? null : Icon.ToBitmap(); }
    }
    protected override void OnShown(EventArgs e) {
        base.OnShown(e);
        FitToWorkArea();
    }
    bool Fits(Control c) {
        if(c==null||!c.Visible||c.Width<=0||c.Height<=0)return false;
        for(Control p=c;p.Parent!=null;p=p.Parent)
            if(!p.Parent.ClientRectangle.Contains(p.Bounds))return false;
        return true;
    }
    bool LayoutCheck() {
        Change(0);ApplyLayoutRows();PerformLayout();Application.DoEvents();
        bool ok=coverReplace.Checked&&CoverJobMode()=="COVER_REPLACE"&&Fits(coverReplace)&&Fits(coverAdd)&&Fits(coverInplace);
        coverAdd.Checked=true;ok=ok&&CoverJobMode()=="COVER";coverReplace.Checked=true;
        ok=ok&&Fits(mark)&&Fits(bar)&&Fits(now)&&Fits(progressText)&&Fits(go);
        Change(1);PerformLayout();Application.DoEvents();
        return ok&&!coverOptions.Visible&&Fits(mark)&&Fits(bar)&&Fits(go);
    }
    [STAThread] static void Main(string[] args) {
        Application.EnableVisualStyles();
        Application.SetCompatibleTextRenderingDefault(false);
        using (var win = new PanelApp()) {
            if(args.Length==1&&args[0]=="--layout-check"){
                win.Show();Application.DoEvents();
                bool ok=win.LayoutCheck();
                win.Size=win.MinimumSize;Application.DoEvents();
                ok=win.LayoutCheck()&&ok;
                win.Close();Environment.ExitCode=ok?0:1;return;
            }
            if (args.Length == 1 && args[0] == "--check") {
                win.Show(); Application.DoEvents();
                using (var b = new Bitmap(win.ClientSize.Width,win.ClientSize.Height)) {
                    win.DrawToBitmap(b,win.ClientRectangle); b.Save("panel.png",System.Drawing.Imaging.ImageFormat.Png);
                }
                win.Close(); return;
            }
            if (args.Length == 2 && args[0] == "--test") {
                win.Shown += (s,e) => {
                    win.readyTarget=DesktopOutput("ALFA Test");Directory.CreateDirectory(win.readyTarget);
                    win.Choose(new[] {args[1]}); win.StartJob();
                    var timer = new System.Windows.Forms.Timer {Interval = 300};
                    timer.Tick += (t,z) => { if (win.proc == null) {
                        timer.Stop(); File.WriteAllLines("test.log",win.log.Items.Cast<string>(),Encoding.UTF8);
                        win.Close(); timer.Dispose();
                    }};
                    timer.Start();
                };
            }
            Application.Run(win);
        }
    }
}
