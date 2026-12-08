import psutil

class DISK:
    
    def _get_disk_use(self) -> float:
        return psutil.disk_usage("/").percent