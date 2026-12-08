import psutil

class CPU:
    
    def _get_cpu_use(self):
        return psutil.cpu_percent(interval=0.1)
    