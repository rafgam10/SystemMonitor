import psutil

class RAM:
    
    def _get_ram_use(self) -> float:
        return psutil.virtual_memory().percent
    
    def _get_ram_total(self):
        return psutil.virtual_memory().total
    
    