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
    public static void main(String[] args) throws Exception {
        String mode = args[0];
        int warm = Integer.parseInt(args[1]), count = Integer.parseInt(args[2]);
        for (int i = -warm; i < count; i++) {
            long start = System.nanoTime();
            long value = switch (mode) {
                case "array" -> array();
                case "allocation" -> allocation();
                case "zip" -> zip();
                default -> throw new IllegalArgumentException(mode);
            };
            long elapsed = System.nanoTime() - start;
            sink = value;
            if (i >= 0) System.out.println(elapsed + "," + value);
        }
    }
}
