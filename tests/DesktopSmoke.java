import java.awt.*;
import java.awt.image.BufferedImage;
import javax.swing.*;

public final class DesktopSmoke {
    public static void main(String[] args) throws Exception {
        if (GraphicsEnvironment.isHeadless()) throw new AssertionError("headless");
        SwingUtilities.invokeAndWait(() -> {
            JFrame frame = new JFrame("GG2 desktop validation");
            try {
                frame.add(new JLabel("Minecraft"));
                frame.setSize(180, 80);
                frame.setVisible(true);
                Toolkit.getDefaultToolkit().sync();
                var image = new BufferedImage(180, 80, BufferedImage.TYPE_INT_ARGB);
                Graphics2D g = image.createGraphics();
                try { frame.paintAll(g); } finally { g.dispose(); }
                if (!frame.isShowing()) throw new AssertionError("AWT window");
            } finally { frame.dispose(); }
        });
        System.out.println("Desktop smoke passed");
        System.exit(0);
    }
}
