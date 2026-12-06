import java.util.SplittableRandom;

public final class C2SchedulerProbe {
    private static volatile long published;
    private static volatile Cell escaped;
    private static final class Cell {
        final long value;
        final Cell next;
        Cell(long value, Cell next) { this.value = value; this.next = next; }
    }

    // Independent primitive loads, arithmetic, condition codes and a loop exit.
    static long kernelLoads(int[] a, long[] b, double[] d, int base) {
        long sum = 0;
        for (int i = 0; i < 32; i++) {
            int k = (base + i) & 255;
            int x = a[k], y = a[(k + 17) & 255];
            long z = b[(k + 31) & 255];
            double f = d[(k + 71) & 255];
            long t = (long)x * y + z;
            sum = Long.rotateLeft(sum, 7) ^ (x < y ? t : -t)
                    ^ Double.doubleToRawLongBits(f * 0.25 + 1.0);
        }
        return sum;
    }

    // Both register banks have overlapping live ranges.
    static long kernelPressure(long[] a, double[] b, int j) {
        long p0=a[j], p1=a[j+1], p2=a[j+2], p3=a[j+3], p4=a[j+4], p5=a[j+5],
             p6=a[j+6], p7=a[j+7], p8=a[j+8], p9=a[j+9], p10=a[j+10], p11=a[j+11],
             p12=a[j+12], p13=a[j+13], p14=a[j+14], p15=a[j+15];
        double q0=b[j], q1=b[j+1], q2=b[j+2], q3=b[j+3], q4=b[j+4], q5=b[j+5],
               q6=b[j+6], q7=b[j+7], q8=b[j+8], q9=b[j+9], q10=b[j+10], q11=b[j+11],
               q12=b[j+12], q13=b[j+13], q14=b[j+14], q15=b[j+15];
        long h = (p0*p15 + p1*p14) ^ (p2*p13 - p3*p12) ^ (p4*p11 + p5*p10)
                ^ (p6*p9 - p7*p8);
        double f = ((q0*q15 + q1*q14) - (q2*q13 + q3*q12))
                 + ((q4*q11 - q5*q10) + (q6*q9 - q7*q8));
        return h ^ Double.doubleToRawLongBits(f) ^ published;
    }

    static long kernelRefs(Cell[] roots, int slot, long value) {
        Cell old = roots[slot];
        Cell node = new Cell(value, old);
        roots[slot] = node;
        escaped = node;
        long h = 0;
        for (Cell p = node; p != null; p = p.next) h = Long.rotateLeft(h, 3) ^ p.value;
        return h;
    }

    static long kernelExceptions(int[] a, int idx, int divisor) {
        long v;
        try { v = a[idx] / divisor; }
        catch (NullPointerException e) { v = 0x1234; }
        catch (ArrayIndexOutOfBoundsException e) { v = 0x5678; }
        catch (ArithmeticException e) { v = 0x9abc; }
        return v ^ published;
    }

    public static void main(String[] args) {
        SplittableRandom random = new SplittableRandom(0x7735L);
        int[] a = new int[256];
        long[] b = new long[256];
        double[] d = new double[256];
        for (int i=0; i<256; i++) {
            a[i]=random.nextInt(); b[i]=random.nextLong(); d[i]=random.nextDouble(-1024, 1024);
        }
        Cell[] roots = new Cell[32];
        long checksum = 0;
        for (int i=0; i<5000; i++) {
            published = b[i & 255];
            long r = kernelLoads(a,b,d,i) ^ kernelPressure(b,d,i % 241);
            r ^= kernelRefs(roots, i & 31, r);
            r ^= kernelExceptions((i % 13 == 0) ? null : a, (i % 17 == 0) ? 256 : i & 255,
                                  (i % 19 == 0) ? 0 : (i % 31) + 1);
            checksum = Long.rotateLeft(checksum, 11) ^ r;
            if ((i & 127) == 127) {
                java.util.Arrays.fill(roots, null);
                if ((i & 1023) == 1023) System.gc();
            }
        }
        if (escaped == null) throw new AssertionError("missing escaped object");
        System.out.printf("GG2_C2_CHECKSUM=%016x%n", checksum);
    }
}
