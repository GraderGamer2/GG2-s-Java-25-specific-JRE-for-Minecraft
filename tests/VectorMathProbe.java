import jdk.incubator.vector.*;
import java.util.Locale;

public final class VectorMathProbe {
    static final String[] OPS = {"ACOS", "ASIN", "ATAN2", "ATAN", "CBRT", "COS", "COSH", "EXP", "EXPM1", "HYPOT", "LOG10", "LOG1P", "LOG", "POW", "SIN", "SINH", "TAN", "TANH"};
    static final double[] VALUES = {-0.0, 0.0, -1.0, 1.0, -0.5, 0.5, -2.0, 2.0,
        -0.125, 0.125, -8.0, 8.0, -32.0, 32.0, Math.PI, -Math.PI,
        Double.NaN, Double.NEGATIVE_INFINITY, Double.POSITIVE_INFINITY, 1e-12,
        -1e-12, 1e-4, -1e-4, 0.999999, -0.999999, 3.5, -3.5, 0.75,
        -0.75, 10.0, -10.0, 1.5};
    static volatile long sink;
    static DoubleVector apply(String op, DoubleVector a, DoubleVector b) {
        return switch (op) {
            case "ACOS" -> a.lanewise(VectorOperators.ACOS);
            case "ASIN" -> a.lanewise(VectorOperators.ASIN);
            case "ATAN2" -> a.lanewise(VectorOperators.ATAN2, b);
            case "ATAN" -> a.lanewise(VectorOperators.ATAN);
            case "CBRT" -> a.lanewise(VectorOperators.CBRT);
            case "COS" -> a.lanewise(VectorOperators.COS);
            case "COSH" -> a.lanewise(VectorOperators.COSH);
            case "EXP" -> a.lanewise(VectorOperators.EXP);
            case "EXPM1" -> a.lanewise(VectorOperators.EXPM1);
            case "HYPOT" -> a.lanewise(VectorOperators.HYPOT, b);
            case "LOG10" -> a.lanewise(VectorOperators.LOG10);
            case "LOG1P" -> a.lanewise(VectorOperators.LOG1P);
            case "LOG" -> a.lanewise(VectorOperators.LOG);
            case "POW" -> a.lanewise(VectorOperators.POW, b);
            case "SIN" -> a.lanewise(VectorOperators.SIN);
            case "SINH" -> a.lanewise(VectorOperators.SINH);
            case "TAN" -> a.lanewise(VectorOperators.TAN);
            case "TANH" -> a.lanewise(VectorOperators.TANH);
            default -> throw new IllegalArgumentException(op);
        };
    }
    static FloatVector apply(String op, FloatVector a, FloatVector b) {
        return switch (op) {
            case "ACOS" -> a.lanewise(VectorOperators.ACOS);
            case "ASIN" -> a.lanewise(VectorOperators.ASIN);
            case "ATAN2" -> a.lanewise(VectorOperators.ATAN2, b);
            case "ATAN" -> a.lanewise(VectorOperators.ATAN);
            case "CBRT" -> a.lanewise(VectorOperators.CBRT);
            case "COS" -> a.lanewise(VectorOperators.COS);
            case "COSH" -> a.lanewise(VectorOperators.COSH);
            case "EXP" -> a.lanewise(VectorOperators.EXP);
            case "EXPM1" -> a.lanewise(VectorOperators.EXPM1);
            case "HYPOT" -> a.lanewise(VectorOperators.HYPOT, b);
            case "LOG10" -> a.lanewise(VectorOperators.LOG10);
            case "LOG1P" -> a.lanewise(VectorOperators.LOG1P);
            case "LOG" -> a.lanewise(VectorOperators.LOG);
            case "POW" -> a.lanewise(VectorOperators.POW, b);
            case "SIN" -> a.lanewise(VectorOperators.SIN);
            case "SINH" -> a.lanewise(VectorOperators.SINH);
            case "TAN" -> a.lanewise(VectorOperators.TAN);
            case "TANH" -> a.lanewise(VectorOperators.TANH);
            default -> throw new IllegalArgumentException(op);
        };
    }
    static double scalar(String op, double a, double b) {
        return switch (op) {
            case "ACOS" -> StrictMath.acos(a);
            case "ASIN" -> StrictMath.asin(a);
            case "ATAN2" -> StrictMath.atan2(a, b);
            case "ATAN" -> StrictMath.atan(a);
            case "CBRT" -> StrictMath.cbrt(a);
            case "COS" -> StrictMath.cos(a);
            case "COSH" -> StrictMath.cosh(a);
            case "EXP" -> StrictMath.exp(a);
            case "EXPM1" -> StrictMath.expm1(a);
            case "HYPOT" -> StrictMath.hypot(a, b);
            case "LOG10" -> StrictMath.log10(a);
            case "LOG1P" -> StrictMath.log1p(a);
            case "LOG" -> StrictMath.log(a);
            case "POW" -> StrictMath.pow(a, b);
            case "SIN" -> StrictMath.sin(a);
            case "SINH" -> StrictMath.sinh(a);
            case "TAN" -> StrictMath.tan(a);
            case "TANH" -> StrictMath.tanh(a);
            default -> throw new IllegalArgumentException(op);
        };
    }
    static void verify(String op, double actual, double expected, double ulp) {
        if (Double.isNaN(expected) && Double.isNaN(actual)) return;
        if (expected == actual) {
            if (expected == 0.0 && Double.doubleToLongBits(expected) != Double.doubleToLongBits(actual))
                throw new AssertionError(op + ": signed zero mismatch");
            return;
        }
        if (!Double.isFinite(expected) || !Double.isFinite(actual)
                || Math.abs(actual - expected) > 8.0 * ulp)
            throw new AssertionError(op + ": expected=" + expected + " got=" + actual);
    }
    static void doubles(String op, VectorSpecies<Double> species, int rounds) {
        int n = species.length();
        double[] a = VALUES.clone(), b = new double[a.length], out = new double[a.length];
        for (int i = 0; i < b.length; i++) b[i] = VALUES[(i * 7 + 3) % b.length];
        // Rotate vector positions; consume a result each iteration to retain work.
        for (int i = 0; i < 4000; i++) {
            int offset = (i % (a.length / n)) * n;
            var v = apply(op, DoubleVector.fromArray(species, a, offset), DoubleVector.fromArray(species, b, offset));
            sink ^= Double.doubleToLongBits(v.lane(i % n));
        }
        for (int offset = 0; offset < a.length; offset += n)
            apply(op, DoubleVector.fromArray(species, a, offset), DoubleVector.fromArray(species, b, offset)).intoArray(out, offset);
        for (int i = 0; i < a.length; i++) {
            double expected = scalar(op, a[i], b[i]);
            verify(op + "/double/" + species.vectorBitSize(), out[i], expected, Math.ulp(expected));
        }
        if (rounds == 0) return;
        // Finite, normal inputs for throughput; avoid repeatedly benchmarking
        // only exceptional scalar fallback cases. Same workload across builds.
        for (int i = 0; i < a.length; i++) { a[i] = 0.125 + i * 0.025; b[i] = 0.5 + i * 0.03125; }
        long checksum = 0;
        long start = System.nanoTime();
        for (int i = 0; i < rounds; i++) {
            int offset = (i % (a.length / n)) * n;
            var v = apply(op, DoubleVector.fromArray(species, a, offset), DoubleVector.fromArray(species, b, offset));
            checksum = Long.rotateLeft(checksum, 1) ^ Double.doubleToLongBits(v.lane(i % n));
        }
        long elapsed = System.nanoTime() - start;
        sink = checksum;
        System.out.printf(Locale.ROOT, "RESULT,%s,double,%d,%d,%d,%s%n", op, species.vectorBitSize(), elapsed, (long)rounds * n, Long.toUnsignedString(checksum));
    }
    static void floats(String op, VectorSpecies<Float> species, int rounds) {
        int n = species.length();
        float[] a = new float[VALUES.length], b = new float[a.length], out = new float[a.length];
        for (int i = 0; i < a.length; i++) { a[i] = (float)VALUES[i]; b[i] = (float)VALUES[(i * 7 + 3) % b.length]; }
        for (int i = 0; i < 4000; i++) {
            int offset = (i % (a.length / n)) * n;
            var v = apply(op, FloatVector.fromArray(species, a, offset), FloatVector.fromArray(species, b, offset));
            sink ^= Float.floatToIntBits(v.lane(i % n));
        }
        for (int offset = 0; offset < a.length; offset += n)
            apply(op, FloatVector.fromArray(species, a, offset), FloatVector.fromArray(species, b, offset)).intoArray(out, offset);
        for (int i = 0; i < a.length; i++) {
            float expected = (float)scalar(op, a[i], b[i]);
            verify(op + "/float/" + species.vectorBitSize(), out[i], expected, Math.ulp(expected));
        }
        if (rounds == 0) return;
        for (int i = 0; i < a.length; i++) { a[i] = 0.125f + i * 0.025f; b[i] = 0.5f + i * 0.03125f; }
        long checksum = 0;
        long start = System.nanoTime();
        for (int i = 0; i < rounds; i++) {
            int offset = (i % (a.length / n)) * n;
            var v = apply(op, FloatVector.fromArray(species, a, offset), FloatVector.fromArray(species, b, offset));
            checksum = Long.rotateLeft(checksum, 1) ^ Float.floatToIntBits(v.lane(i % n));
        }
        long elapsed = System.nanoTime() - start;
        sink = checksum;
        System.out.printf(Locale.ROOT, "RESULT,%s,float,%d,%d,%d,%s%n", op, species.vectorBitSize(), elapsed, (long)rounds * n, Long.toUnsignedString(checksum));
    }
    public static void main(String[] args) {
        int rounds = args.length == 0 ? 0 : Integer.parseInt(args[0]);
        if (rounds < 0) throw new IllegalArgumentException("negative rounds");
        for (String op : OPS) {
            doubles(op, DoubleVector.SPECIES_128, rounds);
            doubles(op, DoubleVector.SPECIES_256, rounds);
            floats(op, FloatVector.SPECIES_128, rounds);
            floats(op, FloatVector.SPECIES_256, rounds);
        }
        System.out.println("Vector math smoke passed: 18 operators, 2 precisions, 2 widths");
    }
}
