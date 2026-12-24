import com.tom_roush.pdfbox.cos.COSName;
import com.tom_roush.pdfbox.io.MemoryUsageSetting;
import com.tom_roush.pdfbox.pdmodel.*;
import com.tom_roush.pdfbox.text.*;
import java.io.File;
import java.util.*;

/** Odczyt warstwy tekstowej dużego skanu strona po stronie przy ograniczonej stercie: strumienie pliku w pamięci albo w pliku roboczym. */
public class PdfPamiec extends PDFTextStripper {
    static long[][] zajete;
    long skrot = 7; PDPage tylko;
    PdfPamiec() throws java.io.IOException { setSortByPosition(true); }
    @Override protected void processTextPosition(TextPosition p) { skrot = skrot * 31 + p.getUnicode().hashCode(); skrot = skrot * 31 + (long) (p.getXDirAdj() * 100); }
    @Override protected void processPages(PDPageTree t) throws java.io.IOException {
        if (tylko == null) { super.processPages(t); return; }
        final PDPage p = tylko;
        super.processPages(new PDPageTree() { @Override public Iterator<PDPage> iterator() { return Collections.singletonList(p).iterator(); } });
    }
    static long uzyte() { Runtime r = Runtime.getRuntime(); return (r.totalMemory() - r.freeMemory()) >> 20; }
    static String gc(String k) { try { return (String) Class.forName("android.os.Debug").getMethod("getRuntimeStat", String.class).invoke(null, k); } catch (Throwable t) { return "?"; } }

    public static void main(String[] a) throws Throwable {
        File f = new File(a[0]); boolean plik = a[1].contains("plik"), strona = a[1].contains("strona"); int mb = Integer.parseInt(a[2]);
        try { Object vm = Class.forName("dalvik.system.VMRuntime").getMethod("getRuntime").invoke(null); vm.getClass().getMethod("clearGrowthLimit").invoke(vm); } catch (Throwable t) { System.out.println("limit: " + t); }
        zajete = new long[mb][]; for (int i = 0; i < mb; i++) zajete[i] = new long[131072];
        File tmp = new File(f.getParentFile(), "robocze"); tmp.mkdirs();
        long t0 = System.nanoTime();
        PDDocument d = plik ? PDDocument.load(f, MemoryUsageSetting.setupMixed(24L << 20).setTempDir(tmp)) : PDDocument.load(f);
        long t1 = System.nanoTime(); long po = uzyte();
        List<PDPage> s = new ArrayList<>(); if (strona) for (PDPage p : d.getPages()) s.add(p);
        int n = d.getNumberOfPages(); long h = 0, max = 0; long[] cz = new long[n];
        for (int i = 0; i < n; i++) { long q = System.nanoTime();
            PdfPamiec r = new PdfPamiec(); if (strona) { r.tylko = s.get(i); r.setStartPage(1); r.setEndPage(1); } else { r.setStartPage(i + 1); r.setEndPage(i + 1); }
            r.getText(d); h = h * 31 + r.skrot; max = Math.max(max, uzyte()); cz[i] = System.nanoTime() - q; }
        long t2 = System.nanoTime(); s.clear(); d.close(); d = null;
        System.gc(); Thread.sleep(100); System.gc(); long wolne = (Runtime.getRuntime().maxMemory() >> 20) - uzyte();
        Arrays.sort(cz);
        System.out.printf(Locale.ROOT, "WYNIK %-14s stron=%d sterta=%d MB otwarcie=%.2f s tekst=%.2f s (mediana %.1f ms, max %.0f ms) po otwarciu=%d MB szczyt=%d MB wolne po GC=%d MB gc=%s czas_gc=%s ms blokujace=%s/%s ms skrot=%x zajete=%d%n",
            a[1], n, Runtime.getRuntime().maxMemory() >> 20, (t1 - t0) / 1e9, (t2 - t1) / 1e9, cz[n / 2] / 1e6, cz[n - 1] / 1e6, po, max, wolne,
            gc("art.gc.gc-count"), gc("art.gc.gc-time"), gc("art.gc.blocking-gc-count"), gc("art.gc.blocking-gc-time"), h, zajete.length);
    }
}
