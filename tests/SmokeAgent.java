import java.lang.instrument.Instrumentation;
public final class SmokeAgent {
    public static void premain(String args, Instrumentation instrumentation) {
        if (instrumentation == null) throw new AssertionError("missing instrumentation");
        System.setProperty("gg2.agent", "true");
    }
}
