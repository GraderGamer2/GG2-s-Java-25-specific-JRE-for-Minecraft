import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.*;
import java.net.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.lang.reflect.*;
import java.util.*;
import java.util.zip.*;
import javax.imageio.ImageIO;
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
        // Exercise integer sorting over different patterns and enough repeated
        // calls to allow C2 and its SIMD dispatch to become hot.
        Random sortRandom = new Random(271828);
        int[] original = new int[8192];
        for (int i = 0; i < original.length; i++) original[i] = sortRandom.nextInt();
        for (int round = 0; round < 96; round++) {
            int[] sorted = original.clone();
            sorted[round] = round;
            int[] expectedInput = sorted.clone();
            Arrays.sort(sorted);
            for (int i = 1; i < sorted.length; i++)
                check(sorted[i - 1] <= sorted[i], "SIMD integer sort order");
            // Compare exact contents using the separate object sorting implementation.
            Integer[] reference = new Integer[expectedInput.length];
            for (int i = 0; i < reference.length; i++) reference[i] = expectedInput[i];
            Arrays.sort(reference);
            for (int i = 0; i < sorted.length; i++)
                check(sorted[i] == reference[i], "SIMD integer sort data");
        }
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
        // Compare several compression levels, raw deflate, and streaming
        // buffers. Exercise both compressible and incompressible content.
        for (int level : new int[] {0, 1, 6, 9}) {
            for (boolean raw : new boolean[] {false, true}) {
                byte[] input = level % 2 == 0 ? new byte[256 * 1024] : data;
                Deflater def = new Deflater(level, raw);
                Inflater inf = new Inflater(raw);
                var packed = new ByteArrayOutputStream();
                try {
                    try (var stream = new DeflaterOutputStream(packed, def, 257)) {
                        stream.write(input);
                    }
                    try (var stream = new InflaterInputStream(
                            new ByteArrayInputStream(packed.toByteArray()), inf, 131)) {
                        check(Arrays.equals(input, stream.readAllBytes()), "deflate level " + level);
                    }
                } finally { def.end(); inf.end(); }
            }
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
        ByteArrayOutputStream png = new ByteArrayOutputStream();
        check(ImageIO.write(image, "png", png), "PNG encode");
        BufferedImage decoded = ImageIO.read(new ByteArrayInputStream(png.toByteArray()));
        check(decoded != null && decoded.getWidth() == image.getWidth()
                && decoded.getRGB(0, 0) == image.getRGB(0, 0), "PNG decode");
        check(java.text.NumberFormat.getNumberInstance(Locale.US).format(1234.5).equals("1,234.5"), "US locale");
        BufferedImage rgb = new BufferedImage(32, 32, BufferedImage.TYPE_INT_RGB);
        Graphics2D rgbGraphics = rgb.createGraphics();
        rgbGraphics.setColor(new Color(40, 100, 160));
        rgbGraphics.fillRect(0, 0, 32, 32);
        rgbGraphics.dispose();
        var jpeg = new ByteArrayOutputStream();
        check(ImageIO.write(rgb, "jpeg", jpeg), "JPEG encode");
        var jpegImage = ImageIO.read(new ByteArrayInputStream(jpeg.toByteArray()));
        check(jpegImage != null && jpegImage.getWidth() == 32 && jpegImage.getHeight() == 32, "JPEG decode");
        var cs = java.awt.color.ColorSpace.getInstance(java.awt.color.ColorSpace.CS_LINEAR_RGB);
        var converted = new java.awt.image.ColorConvertOp(cs, null).filter(rgb, null);
        check(converted.getWidth() == 32 && converted.getHeight() == 32, "LCMS color conversion");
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
