import ctypes
from ctypes import wintypes
import sys

OPEN_EXISTING = 3
FILE_ATTRIBUTE_NORMAL = 0x00000080
INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
IOCTL_DISK_GET_DRIVE_GEOMETRY = 0x00070000

MEDIA_TYPES = {0: "Unknown", 11: "RemovableMedia", 12: "FixedMedia"}

class DISK_GEOMETRY(ctypes.Structure):
    _fields_ = [
        ("Cylinders", ctypes.c_int64),
        ("MediaType", ctypes.c_int),
        ("TracksPerCylinder", wintypes.DWORD),
        ("SectorsPerTrack", wintypes.DWORD),
        ("BytesPerSector", wintypes.DWORD),
    ]

kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)

kernel32.CreateFileW.argtypes = [
    wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD,
    ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE
]
kernel32.CreateFileW.restype = wintypes.HANDLE

kernel32.DeviceIoControl.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
    ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p
]
kernel32.DeviceIoControl.restype = wintypes.BOOL

# Настраиваем типы для ReadFile, чтобы избежать ошибок с 64-битными указателями
kernel32.ReadFile.argtypes = [
    wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD,
    ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p
]
kernel32.ReadFile.restype = wintypes.BOOL

device_path = r"\\.\PhysicalDrive0"
print(f"[RING 3] Попытка открыть: {device_path}")

# Возвращаем 0
h_device = kernel32.CreateFileW(
    device_path,
    0,                      # <- ВЕРНУЛИ 0
    0x00000001 | 0x00000002,
    None,
    OPEN_EXISTING,
    FILE_ATTRIBUTE_NORMAL,
    None
)

if h_device == INVALID_HANDLE_VALUE:
    print(f"[ОШИБКА ЯДРА] Код ошибки Win32: {ctypes.get_last_error()}")
    sys.exit(1)

print(f"[УСПЕХ] Дескриптор получен! HANDLE = {hex(h_device)}")

geometry = DISK_GEOMETRY()
bytes_returned = wintypes.DWORD(0)

success = kernel32.DeviceIoControl(
    h_device, IOCTL_DISK_GET_DRIVE_GEOMETRY,
    None, 0, ctypes.byref(geometry), ctypes.sizeof(geometry),
    ctypes.byref(bytes_returned), None
)

if not success:
    print(f"[ОШИБКА ДРАЙВЕРА] Код ошибки Win32: {ctypes.get_last_error()}")
    kernel32.CloseHandle(h_device)
    sys.exit(1)

print(f"[УСПЕХ] Драйвер вернул {bytes_returned.value} байт")

# --- ЭКСПЕРИМЕНТ Б: Попытка чтения сырых байт ---
print("\n[ЭКСПЕРИМЕНТ Б] Попытка прочитать 512 байт (MBR) с диска...")
raw_sector = ctypes.create_string_buffer(512)
read_bytes = wintypes.DWORD(0)
res = kernel32.ReadFile(h_device, raw_sector, 512, ctypes.byref(read_bytes), None)
print(f"Результат ReadFile: {res}, Код ошибки: {ctypes.get_last_error()}")
# ------------------------------------------------

kernel32.CloseHandle(h_device)
print("[СИСТЕМА] Дескриптор закрыт.")