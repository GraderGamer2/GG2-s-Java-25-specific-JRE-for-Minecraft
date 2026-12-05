import java.io.*;
import java.util.*;
import java.util.zip.*;

public final class PerfProbe {
    static volatile long sink;
    static final int N = 1 << 18;
    static final byte[] data = new byte[N];
    static final int[] ints = new int[N];
    static {
        Random r = new Random(12345);
        for (int i = 0; i < N; i++) {
            data[i] = (byte)(i % 8 == 0 ? r.nextInt(256) : i % 17);
            ints[i] = r.nextInt();
        }
    }
    static long array() {
        int[] dst = new int[N];
        System.arraycopy(ints, 0, dst, 0, N);
        long result = 0;
        for (int i = 0; i < N; i++) result += (dst[i] * 31L) ^ i;
        return result;
    }
    static long allocation() {
        var retained = new ArrayList<byte[]>();
        long sum = 0;
        for (int i = 0; i < 12000; i++) {
            byte[] b = new byte[4096 + (i & 255)];
            b[0] = (byte)i;
            if ((i & 31) == 0) retained.add(b);
            sum += b[0];
        }
        for (byte[] b : retained) sum += b.length + b[0];
        return sum;
    }
    static long zip() throws Exception {
        var out = new ByteArrayOutputStream();
        try (var stream = new DeflaterOutputStream(out)) { stream.write(data); }
        byte[] decoded;
        try (var in = new InflaterInputStream(new ByteArrayInputStream(out.toByteArray()))) {
            decoded = in.readAllBytes();
        }
        if (!Arrays.equals(data, decoded)) throw new AssertionError("compression mismatch");
        return decoded.length;
    }
    static final class Node {
        Node next;
        int value;
        Node(int value, Node next) { this.value = value; this.next = next; }
    }
    static long objects() {
        Node[] roots = new Node[4096];
        long sum = 0;
        for (int i = 0; i < 65536; i++) {
            int k = i & 4095;
            roots[k] = new Node(ints[i], roots[k]);
        }
        for (Node root : roots) for (Node n = root; n != null; n = n.next) sum += n.value;
        return sum;
    }
    static long math() {
        float[] a = new float[N];
        for (int i = 0; i < N; i++) a[i] = (ints[i] & 255) * 0.25f + 1.0f;
        long sum = 0;
        for (int i = 0; i < N; i++) sum += (long)(a[i] * a[i] + 3.0f);
        return sum;
    }
    static long branches() {
        long sum = 0;
        for (int x : ints) {
            if ((x & 15) == 0) sum += x * 3L;
            else if ((x & 3) == 1) sum -= x;
            else sum += x >>> 3;
        }
        return sum;
    }
    public static void main(String[] args) throws Exception {
        String mode = args[0];
        int warm = Integer.parseInt(args[1]), count = Integer.parseInt(args[2]);
        for (int i = -warm; i < count; i++) {
            long start = System.nanoTime();
            long value = switch (mode) {
                case "array" -> array();
                case "allocation" -> allocation();
                case "zip" -> zip();
                case "objects" -> objects();
                case "math" -> math();
                case "branches" -> branches();
                default -> throw new IllegalArgumentException(mode);
            };
            long elapsed = System.nanoTime() - start;
            sink = value;
            if (i >= 0) System.out.println(elapsed + "," + value);
        }
    }
}
