import java.lang.foreign.*;
import java.lang.invoke.MethodHandle;
import java.rmi.Remote;
import java.rmi.RemoteException;
import java.rmi.server.UnicastRemoteObject;
import jdk.incubator.vector.DoubleVector;
import jdk.incubator.vector.VectorOperators;

public final class NativeCoverageSmoke {
    public interface Echo extends Remote {
        int echo(int n) throws RemoteException;
    }
    public static final class EchoImpl implements Echo {
        public int echo(int n) { return n; }
    }
    static void check(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }
    public static void main(String[] args) throws Throwable {
        // FFM default lookup must continue to reach the math library retained
        // by libsyslookup, and actual native call/return must remain correct.
        Linker linker = Linker.nativeLinker();
        MethodHandle cos = linker.downcallHandle(linker.defaultLookup().find("cos").orElseThrow(),
                FunctionDescriptor.of(ValueLayout.JAVA_DOUBLE, ValueLayout.JAVA_DOUBLE));
        check(Math.abs((double)cos.invokeExact(0.25) - StrictMath.cos(0.25)) < 1e-14, "FFM cos");
        // Exercise the retained RMI transport locally, no external network.
        System.setProperty("java.rmi.server.hostname", "127.0.0.1");
        EchoImpl impl = new EchoImpl();
        try {
            Echo stub = (Echo)UnicastRemoteObject.exportObject(impl, 0);
            check(stub.echo(42) == 42, "RMI loopback");
        } finally {
            UnicastRemoteObject.unexportObject(impl, true);
        }
        // Vector API: check numerical behavior with 256-bit lanes.
        var species = DoubleVector.SPECIES_256;
        double[] input = {0.125, -0.75, 1.0, 2.25};
        for (int i = 0; i < 20000; i++) {
            var result = DoubleVector.fromArray(species, input, 0).lanewise(VectorOperators.SIN);
            for (int j = 0; j < input.length; j++)
                check(Math.abs(result.lane(j) - StrictMath.sin(input[j])) <= 8 * Math.ulp(StrictMath.sin(input[j])),
                      "vector sine");
        }
        // Check the Linux process-spawn helper and inherited runtime ABI.
        Process child = new ProcessBuilder("/bin/echo", "GG2-spawn-ok").start();
        check(new String(child.getInputStream().readAllBytes(), java.nio.charset.StandardCharsets.UTF_8)
                .strip().equals("GG2-spawn-ok") && child.waitFor() == 0, "process spawn");
        System.out.println("Native coverage smoke passed");
    }
}
