"""Read the UFS clean-unmount flag on the disposable VDI without mounting it."""
import binascii
from pathlib import Path
import struct
import subprocess
import tempfile


def read_disk_range(disk, offset, length):
    """Use QEMU to translate VDI block addresses. The guest disk is an input only."""
    filename = str(Path(disk).resolve()).replace(",", ",,")
    options = (f"driver=raw,offset={offset},size={length},file.driver=vdi,"
               f"file.file.driver=file,file.file.filename={filename}")
    with tempfile.TemporaryDirectory() as work:
        result = Path(work) / "sectors"
        subprocess.run(["qemu-img", "dd", "-U", "--image-opts", "if=" + options, "of=" + str(result)],
                       check=True, capture_output=True, timeout=30)
        data = result.read_bytes()
    if len(data) != length:
        raise ValueError("QEMU returned an incomplete disk sector range.")
    return data


def filesystem_offset(disk):
    header = read_disk_range(disk, 512, 512)
    if header[:8] != b"EFI PART":
        raise ValueError("The test disk does not have a GPT partition table.")
    sector, count, size, crc = struct.unpack_from("<QIII", header, 72)
    if size != 128 or not 1 <= count <= 1024:
        raise ValueError("Unexpected GPT entry size or count.")
    entries = read_disk_range(disk, sector * 512, size * count)
    if binascii.crc32(entries) != crc:
        raise ValueError("The GPT partition table checksum did not match.")
    for index in range(count):
        entry = entries[index * size:(index + 1) * size]
        if entry[56:128].decode("utf-16-le").rstrip("\0") == "otherbsdroot":
            return struct.unpack_from("<Q", entry, 32)[0] * 512
    raise ValueError("The otherbsdroot partition was not found.")


def clean_flag(disk, offset):
    # These are the standard little-endian UFS2 primary superblock and fields in
    # sys/ufs/ffs/fs.h: SBLOCK_UFS2, struct fs.fs_clean and struct fs.fs_magic.
    block = read_disk_range(disk, offset + 65536, 1536)
    if struct.unpack_from("<I", block, 1372)[0] != 0x19540119:
        raise ValueError("The partition does not have the UFS2 superblock signature.")
    if block[209] not in (0, 1):
        raise ValueError("The UFS clean-unmount flag had an unexpected value.")
    return block[209]
