"""AEGIS rev 5 design data: every part, its nets, symbol, footprint and JLC/LCSC data.
Single source of truth for the schematic generator, the PCB generator and the JLC exports."""

# ---------------------------------------------------------------- board
# 40 x 30 mm. Harness pads and USB-C on the left (-X) edge. Every script takes its geometry from here.
BOARD = dict(x0=60.0, y0=60.0, x1=100.0, y1=90.0, r=2.0)
ANTENNA_KEEPOUT = None                                 # rev 5 has no radio
LOGO = dict(x=96.4, y=71.2, w=5.0)                     # front-silk AEGIS logo (width mm)
REV_TEXT = ('rev 5.1', 74.1, 88.3)                    # bottom edge, between J2 and SW1, clear of the logo

# ---------------------------------------------------------------- part catalogue
# key -> (value, footprint, LCSC, MPN, manufacturer). All Basic parts except where noted (Extended).
R0603 = 'Resistor_SMD:R_0603_1608Metric'; C0603 = 'Capacitor_SMD:C_0603_1608Metric'
CAT = {
    'R_100k':  ('100k',  R0603, 'C25803', '0603WAF1003T5E', 'UNI-ROYAL'),
    'R_10k':   ('10k',   R0603, 'C25804', '0603WAF1002T5E', 'UNI-ROYAL'),
    'R_5k1':   ('5.1k',  R0603, 'C23186', '0603WAF5101T5E', 'UNI-ROYAL'),
    'R_4k7':   ('4.7k',  R0603, 'C23162', '0603WAF4701T5E', 'UNI-ROYAL'),
    'R_1k':    ('1k',    R0603, 'C21190', '0603WAF1001T5E', 'UNI-ROYAL'),
    'R_100':   ('100',   R0603, 'C22775', '0603WAF1000T5E', 'UNI-ROYAL'),
    'C_100n':  ('100nF 50V', C0603, 'C14663', 'CC0603KRX7R9BB104', 'YAGEO'),
    'C_1u':    ('1uF 50V',   C0603, 'C15849', 'CL10A105KB8NNNC', 'Samsung'),
    'C_10u':   ('10uF 25V',  'Capacitor_SMD:C_0805_2012Metric', 'C15850', 'CL21A106KAYNNNE', 'Samsung'),
    'C_10u50': ('10uF 50V',  'Capacitor_SMD:C_1206_3216Metric', 'C13585', 'CL31A106KBHNNNE', 'Samsung'),
    'LED_G':   ('Green',     'LED_SMD:LED_0805_2012Metric', 'C2297', 'KT-0805G', 'Hubei KENTO'),
    'SS54':    ('SS54',      'Diode_SMD:D_SMA', 'C22452', 'SS54', 'MDD'),
    'B5819W':  ('B5819W',    'Diode_SMD:D_SOD-123', 'C8598', 'B5819W SL', 'Jiangsu Changjing'),
    'FUSE':    ('2A 63V fast', 'Fuse:Fuse_1206_3216Metric', 'C3105', '0466002.NRHF', 'Littelfuse'),                 # Extended
    'TVS':     ('SMBJ20CA', 'Diode_SMD:D_SMB', 'C19077576', 'SMBJ20CA', 'hongjiacheng'),                               # Preferred (no fee); fallback SMBJ22CA C19077577
    'SW':      ('TS-1187A', 'Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A', 'C318884', 'TS-1187A-B-A-B', 'XKB'),
    'HARNESS': ('Harness', 'Connector_Wire:SolderWire-0.75sqmm_1x03_P4.8mm_D1.25mm_OD2.3mm', '', '', ''),
    'USBC':    ('TYPE-C-31-M-12', 'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', 'C165948', 'TYPE-C-31-M-12', 'Korean Hroparts Elec'),  # Extended
    'LDO5':    ('L78M05ABDT-TR', 'Package_TO_SOT_SMD:TO-252-2', 'C58069', 'L78M05ABDT-TR', 'STMicroelectronics'),
    'LDO33':   ('XC6206P332MR-G', 'Package_TO_SOT_SMD:SOT-23-3', 'C5446', 'XC6206P332MR-G', 'Torex Semicon'),
    'HSS':     ('VN7140ASTR', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'C443994', 'VN7140ASTR', 'STMicroelectronics'), # Extended
    'MCU':     ('CH32X035G8U6', 'AEGIS:QFN-28-1EP_4x4mm_P0.4mm_EP2.7x2.7mm_CH32X035', 'C7437027', 'CH32X035G8U6', 'WCH(Jiangsu Qin Heng)'),  # Extended
    'ACC':     ('MMA8451QR1', 'AEGIS:QFN-16_3x3mm_P0.5mm_MMA845xQ', 'C118083', 'MMA8451QR1', 'NXP'),   # Extended
    'TP':      ('TP', 'AEGIS:TestPoint_Pad_D1.5mm', '', '', ''),
    'HOLE':    ('M2', 'AEGIS:MountingHole_2.2mm_M2_Head4mm', '', '', ''),
}
NOBOM = ('TP', 'HOLE', 'HARNESS')      # pads/holes only: not assembled, not in the BOM or CPL

# symbol per catalogue key
SYM = {
    'R_100k':'Device:R','R_10k':'Device:R','R_5k1':'Device:R','R_4k7':'Device:R',
    'R_1k':'Device:R','R_100':'Device:R',
    'C_100n':'Device:C','C_1u':'Device:C','C_10u':'Device:C','C_10u50':'Device:C',
    'LED_G':'Device:LED','SS54':'Device:D_Schottky','B5819W':'Device:D_Schottky','FUSE':'Device:Fuse','TVS':'Device:D_TVS',
    'SW':'Switch:SW_Push','HARNESS':'Connector_Generic:Conn_01x03',
    'USBC':'Connector:USB_C_Receptacle_USB2.0_16P','LDO5':'AEGIS:L78M05','LDO33':'AEGIS:XC6206P332','HSS':'AEGIS:VN7140AS',
    'MCU':'AEGIS:CH32X035G8U6','ACC':'AEGIS:MMA8451Q','TP':'Connector:TestPoint','HOLE':'Mechanical:MountingHole',
}

# ---------------------------------------------------------------- parts
# (ref, catalogue key, {pin: net}, schematic (x,y), pcb (x,y,rot), note)
NC = None
P = []
def part(ref, key, pins, sch, pcb, note='', dnp=False):
    P.append(dict(ref=ref, key=key, pins=pins, sch=sch, pcb=pcb, note=note, dnp=dnp))

# ---- input + protection ------------------------------------------------------
part('J1','HARNESS',{'1':'VIN_RAW','2':'GND','3':'BRAKE'},(30.48,63.5),(62.4,62.6,-90),
     'Harness solder pads (0.75 mm2 / 18 AWG): 1 = +12V switched (ignition), 2 = GND, 3 = brake-lamp wire')
part('F1','FUSE',{'1':'VIN_RAW','2':'VIN_F'},(50.8,50.8),(66.8,62.4,0))
part('D3','TVS',{'1':'GND','2':'VIN_F'},(63.5,58.42),(67.9,66.4,0),'Bidirectional: clamps <=32.4V; blocks nothing at -14V')
part('C3','C_100n',{'1':'VIN_F','2':'GND'},(73.66,58.42),(72.6,66.4,-90))
part('D5','SS54',{'1':'+12V','2':'VIN_F'},(101.6,40.64),(73.6,62.4,180),
     'Series Schottky for the whole 12V rail: blocks reverse battery and brake-wire back-feed into the 12V input (5A, 40V)')
part('C18','C_10u50',{'1':'+12V','2':'GND'},(132.08,58.42),(78.35,64.0,-90))
part('C19','C_100n',{'1':'+12V','2':'GND'},(142.24,58.42),(78.35,67.9,-90))
part('C24','C_10u50',{'1':'+12V','2':'GND'},(152.4,58.42),(75.75,67.25,-90),'Second 10uF 50V: X5R keeps only ~3-5uF each at 12-14V DC bias (rev 5.1)')
part('R24','R_100k',{'1':'+12V','2':'VIN_SNS'},(160.02,58.42),(81.3,66.8,90),'Supply sense 100k/10k. Reads 0V when only USB powers the board')
part('R25','R_10k',{'1':'VIN_SNS','2':'GND'},(170.18,58.42),(86.0,85.6,90))
part('C16','C_100n',{'1':'VIN_SNS','2':'GND'},(180.34,58.42),(87.6,85.6,90))

# ---- linear supply: 12V -> 5V (L78M05) -> 3.3V (XC6206); USB VBUS diode-ORed onto the 5V node ----------------
part('U4','LDO5',{'1':'+12V','2':'GND','3':'5V_REG'},(226.06,63.5),(88.6,65.6,0),
     'L78M05ABDT, 35V input (TVS clamp 32.4V), ~6mA quiescent. ~0.25W at 14.4V and 25mA')
part('C12','C_100n',{'1':'5V_REG','2':'GND'},(243.84,71.12),(83.2,70.3,0),'L78M05 output capacitor (0.1uF min)')
part('D7','B5819W',{'1':'+5V','2':'5V_REG'},(256.54,60.96),(87.4,70.6,0),'5V OR-ing: regulator side')
part('C13','C_10u',{'1':'+5V','2':'GND'},(271.78,71.12),(91.5,70.6,0))
part('U5','LDO33',{'1':'GND','2':'+3.3V','3':'+5V'},(289.56,63.5),(84.3,74.4,0),'XC6206P332, 6V max input, 0.25V dropout')
part('C1','C_1u',{'1':'+5V','2':'GND'},(276.86,86.36),(81.4,74.4,90),'XC6206 input capacitor')
part('C2','C_1u',{'1':'+3.3V','2':'GND'},(304.8,86.36),(87.2,74.4,90),'XC6206 output capacitor')
part('R13','R_1k',{'1':'+3.3V','2':'LED2_A'},(314.96,81.28),(95.6,87.4,90))
part('D2','LED_G',{'1':'GND','2':'LED2_A'},(314.96,96.52),(97.6,87.0,90),'3.3V power')

# ---- lamp driver + sensing ---------------------------------------------------
part('U1','HSS',{'1':'HSS_IN','2':'HSS_SEN','3':'HSS_GND','4':'HSS_MS','5':'+12V','6':'BRAKE','7':'BRAKE','8':'+12V'},(355.6,63.5),(74.0,73.3,0),
     'Protected high-side driver, MultiSense feedback')
part('R31','R_10k',{'1':'LAMP_EN','2':'HSS_IN'},(330.2,48.26),(72.0,77.6,0),'Logic-pin protection resistor (ST recommendation)')
part('R30','R_10k',{'1':'HSS_SEN_IO','2':'HSS_SEN'},(330.2,58.42),(75.0,77.6,0))
part('R28','R_1k',{'1':'HSS_MS','2':'GND'},(381.0,88.9),(75.0,79.2,0),'MultiSense: V = I_lamp / 470 x 1k')
part('R29','R_10k',{'1':'HSS_MS','2':'LAMP_ISNS'},(391.16,81.28),(78.0,79.2,0))
part('C21','C_100n',{'1':'LAMP_ISNS','2':'GND'},(401.32,88.9),(92.4,85.6,90))
part('R27','R_100k',{'1':'LAMP_EN','2':'GND'},(320.04,48.26),(94.0,85.6,90),'Holds the lamp off while the MCU starts')
part('R5','R_100',{'1':'HSS_GND','2':'GND'},(381.0,73.66),(72.0,79.2,0),'GND network, <=120R')
part('D4','TVS',{'1':'BRAKE','2':'GND'},(337.82,78.74),(67.9,74.8,-90),'Clamps transients on the shared brake-lamp wire')
part('R7','R_1k',{'1':'LAMP_EN','2':'LED1_A'},(398.78,50.8),(95.6,84.2,90))
part('D1','LED_G',{'1':'GND','2':'LED1_A'},(398.78,66.04),(97.6,83.0,90),'Lamp-on LED')
part('R22','R_100k',{'1':'BRAKE','2':'BRK_SNS'},(347.98,104.14),(78.0,77.6,0),'Brake-wire sense: 100k/10k, 32V -> 2.9V')
part('R23','R_10k',{'1':'BRK_SNS','2':'GND'},(358.14,104.14),(89.2,85.6,90))
part('C15','C_100n',{'1':'BRK_SNS','2':'GND'},(368.3,104.14),(90.8,85.6,90))

# ---- USB ------------------------------------------------------------------------
usb = {'A1':'GND','A12':'GND','B1':'GND','B12':'GND','A4':'VBUS','A9':'VBUS','B4':'VBUS','B9':'VBUS',
       'A5':'CC1','B5':'CC2','A6':'USB_DP','B6':'USB_DP','A7':'USB_DN','B7':'USB_DN','A8':NC,'B8':NC,'SH':'GND'}
part('J2','USBC',usb,(35.56,154.94),(64.4,84.0,-90),'Service port: firmware and console, lid off only')
part('R8','R_5k1',{'1':'CC1','2':'GND'},(68.58,157.48),(70.6,82.4,90))
part('R9','R_5k1',{'1':'CC2','2':'GND'},(78.74,157.48),(70.6,86.4,90))
part('C8','C_10u',{'1':'VBUS','2':'GND'},(99.06,157.48),(72.6,85.0,90))
part('D8','B5819W',{'1':'+5V','2':'VBUS'},(119.38,152.4),(74.8,84.6,90),
     '5V OR-ing: USB side. VBUS powers the 5V node only, never the 12V rail or the lamp')

# ---- MCU ------------------------------------------------------------------------
# WCH CH32X035G8U6, QFN-28. The exposed pad is the only GND pin. No reset pin: power-on reset only.
mcu = {str(n): NC for n in range(1, 30)}
mcu.update({'2':'+3.3V','29':'GND','8':'VIN_SNS','9':'BRK_SNS','10':'LAMP_ISNS','3':'LAMP_EN','6':'HSS_SEN_IO','23':'ACC_INT1',
            '21':'UART_TX','22':'UART_RX','24':'I2C_SCL','25':'I2C_SDA','26':'USB_DN','27':'USB_DP'})
part('U2','MCU',mcu,(340.36,165.1),(87.4,81.2,0),'USB FS device on PC16/PC17 (no crystal). I2C1 on PC18/PC19 (remap 3), which are the SWD pins')
part('C5','C_100n',{'1':'+3.3V','2':'GND'},(304.8,203.2),(83.2,78.8,0))
part('C20','C_10u',{'1':'+3.3V','2':'GND'},(314.96,203.2),(89.8,74.4,90))
part('SW1','SW',{'1':'+3.3V','2':'BOOT'},(363.22,215.9),(80.6,87.0,0),'BOOT: hold while powering up (plugging in USB) to start the ROM USB bootloader')
part('R20','R_4k7',{'1':'BOOT','2':'USB_DP'},(386.08,195.58),(78.5,82.6,0),'Pulls PC17 (USB D+) up while BOOT is held')

# ---- accelerometer ---------------------------------------------------------------
# NXP MMA8451Q, QFN-16 3x3 (no X-ray at JLC, unlike LGA parts). SA0 = GND -> I2C 0x1C.
part('U8','ACC',{'1':'+3.3V','2':'ACC_BYP','3':NC,'4':'I2C_SCL','5':'GND','6':'I2C_SDA','7':'GND','8':NC,'9':NC,'10':'GND',
                 '11':'ACC_INT1','12':'GND','13':NC,'14':'+3.3V','15':NC,'16':NC},(66.04,226.06),(93.6,80.8,0),
     'I2C address 0x1C (SA0=GND). INT1 to PB12, INT2 unused. Pin 3 is do-not-connect')
part('C22','C_100n',{'1':'ACC_BYP','2':'GND'},(132.08,231.14),(95.4,77.4,90),'MMA8451Q BYP capacitor (75-470nF)')
part('C11','C_100n',{'1':'+3.3V','2':'GND'},(91.44,231.14),(96.9,79.6,90))
part('R18','R_4k7',{'1':'+3.3V','2':'I2C_SDA'},(111.76,223.52),(92.2,77.4,90))
part('R19','R_4k7',{'1':'+3.3V','2':'I2C_SCL'},(121.92,223.52),(93.8,77.4,90))

# ---- test points + holes ---------------------------------------------------------
# harness nets (+12V, GND, BRAKE) are probed on the J1 solder pads. TX/RX: USART1 fallback console (115200 8N1)
for i,(net,xy) in enumerate([('UART_TX',(86.0,88.65)),('UART_RX',(88.5,88.65)),('GND',(91.0,88.65)),('+3.3V',(93.5,88.65))]):
    part('TP%d'%(i+1),'TP',{'1':net},(160.02+i*12.7,220.98),(xy[0],xy[1],0),net)
for i,xy in enumerate([(97.0,64.2),(63.0,76.4)]):
    part('H%d'%(i+1),'HOLE',{},(160.02+i*12.7,254.0),(xy[0],xy[1],0))

# GND fanout placed before autorouting (GND itself is left to the pours): (ref, pad, via (x, y) or None, bend points).
# A None via joins the pad to the previous entry's via. U8's via sits under the package, between its pads.
GND_FANOUT = [
    ('U8', '7', (93.6, 80.8), []),
    ('U8', '12', None, [(94.2, 80.3)]),
    ('U8', '10', None, [(94.2, 81.3)]),
    ('R28', '2', (75.83, 80.55), []),
    ('R5', '2', (72.83, 80.55), []),
    ('R27', '2', (94.0, 83.55), []),
]

PWR_FLAGS = [('GND',(254.0,231.14)),('VIN_F',(264.16,231.14)),('+12V',(274.32,231.14)),('VBUS',(284.48,231.14)),('+5V',(294.64,231.14))]

NETCLASS = {
    'Power':  dict(nets=['VIN_RAW','VIN_F','+12V','BRAKE'], track=0.4, clearance=0.2),
    'Supply': dict(nets=['+3.3V','+5V','5V_REG','VBUS','GND'], track=0.4, clearance=0.2),
}

BLOCKS = [  # schematic section titles: (text, x, y)
    ('INPUT PROTECTION: fuse, bidirectional TVS, series Schottky (reverse battery + brake-wire back-feed)', 20.32, 33.02),
    ('SUPPLY 12V -> 5V (L78M05) -> 3.3V (XC6206); USB VBUS ORed onto 5V', 215.9, 33.02),
    ('LAMP DRIVER (VN7140AS) + SENSE', 330.2, 33.02),
    ('USB-C service port (5.1k CC pull-downs); VBUS -> 5V node through B5819W', 20.32, 132.08),
    ('MCU: WCH CH32X035G8U6 (RISC-V, USB FS on PC16/PC17, ROM USB bootloader)', 299.72, 132.08),
    ('ACCELEROMETER (NXP MMA8451Q, 14-bit, I2C 0x1C)', 20.32, 205.74),
    ('TEST PADS / MOUNTING', 157.48, 205.74),
]
NOTES = [
    ('Pin map: PC0 lamp enable | PA1 lamp-sense enable | PA5 lamp current ADC | PA4 brake-wire ADC | PA3 supply ADC | PB12 accel INT1 | PC18 SDA | PC19 SCL | PC16/PC17 USB | PB10/PB11 USART1 TX/RX', 20.32, 285.0),
    ('The bike brake switch also drives the BRAKE wire; AEGIS only ADDS light (engine braking). The bike brake light never depends on this board.', 20.32, 279.4),
    ('On USB power alone the 12V rail is unpowered (VIN_SNS = 0V): firmware must not drive the lamp unless VIN_SNS shows bike voltage.', 20.32, 273.8),
    ('Programming: hold BOOT (PC17 pulled up) while plugging in USB, or send the console command bootloader. Flash with wchisp.', 20.32, 268.2),
]
