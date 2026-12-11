import java.nio.file.Files;
import java.nio.file.Path;
import java.util.zip.ZipEntry;
import org.apache.commons.compress.archivers.zip.Zip64Mode;
import org.apache.commons.compress.archivers.zip.ZipArchiveEntry;
import org.apache.commons.compress.archivers.zip.ZipArchiveOutputStream;

/** Write each entry directly to the correct ZIP volume. */
public class MakeSplitZip {
    public static void main(String[] args) throws Exception {
        Path output = Path.of(args[0]);
        long bytesPerVolume = Long.parseLong(args[1]);
        int level = Integer.parseInt(args[2]);
        try (ZipArchiveOutputStream zip = new ZipArchiveOutputStream(output.toFile(), bytesPerVolume)) {
            zip.setUseZip64(Zip64Mode.AsNeeded);
            zip.setLevel(level);
            for (int i = 3; i < args.length; i++) {
                Path source = Path.of(args[i]);
                ZipArchiveEntry entry = new ZipArchiveEntry(source.toFile(), source.getFileName().toString());
                entry.setMethod(ZipEntry.DEFLATED);
                entry.setSize(Files.size(source));
                zip.putArchiveEntry(entry);
                Files.copy(source, zip);
                zip.closeArchiveEntry();
            }
        }
    }
}
