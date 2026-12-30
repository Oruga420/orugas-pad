"""Programación de la primera capa del pad. No se emiten mensajes de perilla ni LED."""
from pathlib import Path
import time,sys
import pywinusb.hid as hid
def reports(old=False):
    previous=[0x15,0x1b,0x16,0x09,0x0d,0x61]
    for n in range(1,7):
        mod,code=(4,previous[n-1]) if old else (0,0x67+n)
        for data in ([254,1,1,1],[n,17,1,0,0,0],[n,17,1,1,mod,code],[170,170]):
            yield bytes([3,*data]).ljust(65,b'\0')
def program(old=False):
    devices=[d for d in hid.HidDeviceFilter(vendor_id=0x1189,product_id=0x8890).get_devices() if '&mi_01#' in d.device_path.lower()]
    if len(devices)!=1: raise RuntimeError('Conecta un solo pad USB 1189:8890.')
    d=devices[0]
    d.open(output_only=True)
    try:
        if [(r.report_id,len(r.get_raw_data())) for r in d.find_output_reports()] != [(3,65)]: raise RuntimeError('Interfaz incompatible')
        for report in reports(old):
            if report[1] not in (1,2,3,4,5,6,170,254): raise ValueError('Fuera de rango')
            if not d.send_output_report(list(report)): raise IOError('Error de escritura')
            print(report[:9].hex(' '),flush=True)
            time.sleep(.16 if report[1]==170 else .055)
    finally: d.close()
if __name__=='__main__':
    if sys.argv[1:] not in (['--instalar'],['--alt-anteriores']): sys.exit('Usa --instalar o --alt-anteriores')
    program(sys.argv[1]=='--alt-anteriores')
