import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.lang.reflect.*;
import java.util.*;
import java.util.zip.*;
import javax.crypto.Cipher;
import javax.crypto.spec.SecretKeySpec;

public final class Smoke {
    static native int nativeAnswer();
    static volatile long sink;
    static void check(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }
    static long hot(int n) {
        long total = 0;
        for (int i = 0; i < n; i++) total += i * 3L + 7;
        return total;
    }
    public static void main(String[] args) throws Exception {
        check(Runtime.version().feature() == 25, "Java 25");
        check("true".equals(System.getProperty("gg2.agent")), "instrumentation");
        System.load(args[0]);
        check(nativeAnswer() == 42, "JNI");
        Method method = Smoke.class.getDeclaredMethod("hot", int.class);
        check((long)method.invoke(null, 10) == 205, "reflection");
        for (int i = 0; i < 30000; i++) sink = hot(1000);
        check(sink == 1505500L, "JIT arithmetic");
        byte[] data = new byte[1024 * 1024];
        new Random(42).nextBytes(data);
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        try (ZipOutputStream zip = new ZipOutputStream(out)) {
            zip.putNextEntry(new ZipEntry("test"));
            zip.write(data);
            zip.closeEntry();
        }
        try (ZipInputStream zip = new ZipInputStream(new ByteArrayInputStream(out.toByteArray()))) {
            check(zip.getNextEntry() != null && Arrays.equals(data, zip.readAllBytes()), "zip");
        }
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        var key = new SecretKeySpec(new byte[16], "AES");
        cipher.init(Cipher.ENCRYPT_MODE, key);
        byte[] enc = cipher.doFinal(data);
        var params = cipher.getParameters();
        cipher.init(Cipher.DECRYPT_MODE, key, params);
        check(Arrays.equals(data, cipher.doFinal(enc)), "AES");
        String unicode = "Minecraft \u65e5\u672c\u8a9e \ud83c\udf0d";
        check(unicode.equals(new String(unicode.getBytes(StandardCharsets.UTF_8), StandardCharsets.UTF_8)), "Unicode");
        Path temp = Files.createTempFile("gg2", ".bin");
        try {
            Files.write(temp, data);
            check(Arrays.equals(data, Files.readAllBytes(temp)), "NIO");
        } finally { Files.delete(temp); }
        BufferedImage image = new BufferedImage(64, 64, BufferedImage.TYPE_INT_ARGB);
        Graphics2D g = image.createGraphics();
        g.setFont(new Font("Dialog", Font.PLAIN, 12));
        g.drawString("Minecraft", 1, 20);
        g.dispose();
        check(GraphicsEnvironment.getLocalGraphicsEnvironment().getAvailableFontFamilyNames().length > 0, "fonts");
        try (ServerSocket server = new ServerSocket(0, 1, InetAddress.getLoopbackAddress());
             Socket client = new Socket(InetAddress.getLoopbackAddress(), server.getLocalPort());
             Socket peer = server.accept()) {
            client.getOutputStream().write(42);
            check(peer.getInputStream().read() == 42, "network");
        }
        // Retain some objects, churn the remainder, and request collection.
        var retained = new ArrayList<byte[]>();
        for (int i = 0; i < 12000; i++) {
            byte[] bytes = new byte[32768];
            bytes[0] = (byte)i;
            if (i % 100 == 0) retained.add(bytes);
        }
        System.gc();
        check(retained.size() == 120, "GC");
        System.out.println("Smoke OK");
    }
}
