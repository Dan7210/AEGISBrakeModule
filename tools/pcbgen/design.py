"""AEGIS rev 4 design data: every part, its nets, symbol, footprint and JLC/LCSC data.
Single source of truth for the schematic generator, the PCB generator and the JLC exports."""

# ---------------------------------------------------------------- board
# 52 x 38 mm, ESP32 antenna at the right edge. Every script takes its geometry from here.
BOARD = dict(x0=60.0, y0=60.0, x1=112.0, y1=98.0, r=2.0)
ANTENNA_KEEPOUT = (105.4, 60.0, 112.5, 98.0)          # x0, y0, x1, y1: no copper, tracks or vias (both layers)
LOGO = dict(x=108.7, y=64.6, w=5.6)                    # front-silk AEGIS logo (width mm), on bare laminate beside the antenna
REV_TEXT = ('rev 4.0', 108.7, 95.6)

# ---------------------------------------------------------------- part catalogue
# key -> (value, footprint, LCSC, MPN, manufacturer). All Basic parts except where noted (Extended).
R0603 = 'Resistor_SMD:R_0603_1608Metric'; C0603 = 'Capacitor_SMD:C_0603_1608Metric'
CAT = {
    'R_100k':  ('100k',  R0603, 'C25803', '0603WAF1003T5E', 'UNI-ROYAL'),
    'R_47k':   ('47k',   R0603, 'C25819', '0603WAF4702T5E', 'UNI-ROYAL'),
    'R_20k':   ('20k',   R0603, 'C4184',  '0603WAF2002T5E', 'UNI-ROYAL'),
    'R_10k':   ('10k',   R0603, 'C25804', '0603WAF1002T5E', 'UNI-ROYAL'),
    'R_5k1':   ('5.1k',  R0603, 'C23186', '0603WAF5101T5E', 'UNI-ROYAL'),
    'R_4k7':   ('4.7k',  R0603, 'C23162', '0603WAF4701T5E', 'UNI-ROYAL'),
    'R_1k':    ('1k',    R0603, 'C21190', '0603WAF1001T5E', 'UNI-ROYAL'),
    'R_100':   ('100',   R0603, 'C22775', '0603WAF1000T5E', 'UNI-ROYAL'),
    'C_100n':  ('100nF 50V', C0603, 'C14663', 'CC0603KRX7R9BB104', 'YAGEO'),
    'C_1u':    ('1uF 50V',   C0603, 'C15849', 'CL10A105KB8NNNC', 'Samsung'),
    'C_10u':   ('10uF 25V',  'Capacitor_SMD:C_0805_2012Metric', 'C15850', 'CL21A106KAYNNNE', 'Samsung'),
    'C_22u':   ('22uF 25V',  'Capacitor_SMD:C_0805_2012Metric', 'C45783', 'CL21A226MAQNNNE', 'Samsung'),
    'C_10u50': ('10uF 50V',  'Capacitor_SMD:C_1206_3216Metric', 'C13585', 'CL31A106KBHNNNE', 'Samsung'),
    'LED_G':   ('Green',     'LED_SMD:LED_0805_2012Metric', 'C2297', 'KT-0805G', 'Hubei KENTO'),
    'SS54':    ('SS54',      'Diode_SMD:D_SMA', 'C22452', 'SS54', 'MDD'),
    'B5819W':  ('B5819W',    'Diode_SMD:D_SOD-123', 'C8598', 'B5819W SL', 'Jiangsu Changjing'),
    'FUSE':    ('2A 63V fast', 'Fuse:Fuse_1206_3216Metric', 'C3105', '0466002.NRHF', 'Littelfuse'),                 # Extended
    'TVS':     ('SMBJ20CA', 'Diode_SMD:D_SMB', 'C8832', 'SMBJ20CA', 'RUILON'),                                         # Extended
    'L_12u':   ('12uH 1.5A', 'AEGIS:L_Sunlord_SWPA4020S', 'C96886', 'SWPA4020S120MT', 'Sunlord'),                    # Extended
    'SW':      ('TS-1187A', 'Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A', 'C318884', 'TS-1187A-B-A-B', 'XKB'),
    'HARNESS': ('Harness', 'Connector_Wire:SolderWire-0.75sqmm_1x03_P4.8mm_D1.25mm_OD2.3mm', '', '', ''),
    'USBC':    ('TYPE-C-31-M-12', 'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', 'C165948', 'TYPE-C-31-M-12', 'Korean Hroparts Elec'),  # Extended
    'BUCK':    ('TPS560430XDBVR', 'Package_TO_SOT_SMD:SOT-23-6', 'C524782', 'TPS560430XDBVR', 'TI'),                  # Extended
    'HSS':     ('VN7140ASTR', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'C443994', 'VN7140ASTR', 'STMicroelectronics'), # Extended
    'ESP32':   ('ESP32-C3-WROOM-02-N4', 'RF_Module:ESP32-C3-WROOM-02', 'C2934560', 'ESP32-C3-WROOM-02-N4', 'Espressif'),  # Extended
    'ACC':     ('LIS2DH12TR(TOKMAS)', 'AEGIS:LGA-12_2x2mm_P0.5mm_LIS2DH12', 'C55263869', 'LIS2DH12TR(TOKMAS)', 'Tokmas'),   # Extended
    'TP':      ('TP', 'AEGIS:TestPoint_Pad_D1.5mm', '', '', ''),
    'HOLE':    ('M2', 'MountingHole:MountingHole_2.2mm_M2', '', '', ''),
}
NOBOM = ('TP', 'HOLE', 'HARNESS')      # pads/holes only: not assembled, not in the BOM or CPL

# symbol per catalogue key
SYM = {
    'R_100k':'Device:R','R_47k':'Device:R','R_20k':'Device:R','R_10k':'Device:R','R_5k1':'Device:R','R_4k7':'Device:R',
    'R_1k':'Device:R','R_100':'Device:R',
    'C_100n':'Device:C','C_1u':'Device:C','C_10u':'Device:C','C_22u':'Device:C','C_10u50':'Device:C',
    'LED_G':'Device:LED','SS54':'Device:D_Schottky','B5819W':'Device:D_Schottky','FUSE':'Device:Fuse','TVS':'Device:D_TVS',
    'L_12u':'Device:L','SW':'Switch:SW_Push','HARNESS':'Connector_Generic:Conn_01x03',
    'USBC':'Connector:USB_C_Receptacle_USB2.0_16P','BUCK':'AEGIS:TPS560430X','HSS':'AEGIS:VN7140AS',
    'ESP32':'RF_Module:ESP32-C3-WROOM-02','ACC':'AEGIS:LIS2DH12','TP':'Connector:TestPoint','HOLE':'Mechanical:MountingHole',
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
part('F1','FUSE',{'1':'VIN_RAW','2':'VIN_F'},(50.8,50.8),(67.2,62.4,0))
part('D3','TVS',{'1':'GND','2':'VIN_F'},(63.5,58.42),(71.2,67.9,90),'Bidirectional: clamps <=32.4V; blocks nothing at -14V')
part('C3','C_100n',{'1':'VIN_F','2':'GND'},(73.66,58.42),(67.0,65.6,-90))
part('D5','SS54',{'1':'+12V','2':'VIN_F'},(101.6,40.64),(74.0,62.4,180),
     'Series Schottky for the whole 12V rail: blocks reverse battery and brake-wire back-feed into the 12V input (5A, 40V)')
part('C18','C_10u50',{'1':'+12V','2':'GND'},(132.08,58.42),(80.0,63.88,-90))
part('C19','C_100n',{'1':'+12V','2':'GND'},(142.24,58.42),(82.4,63.22,-90))
part('R24','R_100k',{'1':'+12V','2':'VIN_SNS'},(160.02,58.42),(85.2,62.4,0),'Supply sense 100k/10k. Reads ~0.4V when only USB powers the board')
part('R25','R_10k',{'1':'VIN_SNS','2':'GND'},(170.18,58.42),(101.2,67.6,90))
part('C16','C_100n',{'1':'VIN_SNS','2':'GND'},(180.34,58.42),(99.5,67.6,90))

# ---- buck 12V -> 3.3V ------------------------------------------------------------
part('C12','C_10u50',{'1':'+12V','2':'GND'},(226.06,58.42),(88.2,65.8,0))
part('C17','C_100n',{'1':'+12V','2':'GND'},(236.22,58.42),(90.5,69.4,-90))
part('U4','BUCK',{'1':'CB','2':'GND','3':'FB','4':'+12V','5':'+12V','6':'SW'},(259.08,63.5),(86.6,70.0,90),
     'Adjustable 1.1 MHz, PFM at light load. VOUT = 1.00V x (1 + R34/R35) = 3.35V')
part('C2','C_100n',{'1':'CB','2':'SW'},(281.94,48.26),(84.05,70.0,90))
part('L1','L_12u',{'1':'SW','2':'+3.3V'},(292.1,60.96),(80.8,69.6,180))
part('C1','C_22u',{'1':'+3.3V','2':'GND'},(307.34,58.42),(80.0,73.4,-90))
part('C13','C_22u',{'1':'+3.3V','2':'GND'},(317.5,58.42),(82.2,73.4,-90))
part('R34','R_47k',{'1':'+3.3V','2':'FB'},(271.78,81.28),(88.6,73.8,90))
part('R35','R_20k',{'1':'FB','2':'GND'},(271.78,96.52),(87.0,73.8,-90))
part('R13','R_1k',{'1':'+3.3V','2':'LED2_A'},(297.18,81.28),(88.8,78.6,0))
part('D2','LED_G',{'1':'GND','2':'LED2_A'},(297.18,96.52),(88.8,76.6,0),'3.3V power')

# ---- lamp driver + sensing ---------------------------------------------------
part('U1','HSS',{'1':'HSS_IN','2':'HSS_SEN','3':'HSS_GND','4':'HSS_MS','5':'+12V','6':'BRAKE','7':'BRAKE','8':'+12V'},(355.6,63.5),(72.0,78.0,0),
     'Protected high-side driver, MultiSense feedback')
part('R31','R_10k',{'1':'LAMP_EN','2':'HSS_IN'},(330.2,48.26),(70.6,72.6,0),'Logic-pin protection resistor (ST recommendation)')
part('R30','R_10k',{'1':'HSS_SEN_IO','2':'HSS_SEN'},(330.2,58.42),(70.6,74.3,0))
part('R28','R_1k',{'1':'HSS_MS','2':'GND'},(381.0,88.9),(73.4,84.2,0),'MultiSense: V = I_lamp / 470 x 1k')
part('R29','R_10k',{'1':'HSS_MS','2':'LAMP_ISNS'},(391.16,81.28),(73.4,82.4,0))
part('C21','C_100n',{'1':'LAMP_ISNS','2':'GND'},(401.32,88.9),(100.2,90.4,90))
part('R27','R_100k',{'1':'LAMP_EN','2':'GND'},(320.04,48.26),(88.8,86.6,0),'Holds the lamp off while the ESP32 boots')
part('R5','R_100',{'1':'HSS_GND','2':'GND'},(381.0,73.66),(69.8,82.4,0),'GND network, <=120R')
part('D4','TVS',{'1':'BRAKE','2':'GND'},(337.82,78.74),(64.4,76.65,0),'Clamps transients on the shared brake-lamp wire')
part('R7','R_1k',{'1':'LAMP_EN','2':'LED1_A'},(398.78,50.8),(88.8,84.8,0))
part('D1','LED_G',{'1':'GND','2':'LED1_A'},(398.78,66.04),(88.8,82.6,0),'Lamp-on LED')
part('R22','R_100k',{'1':'BRAKE','2':'BRK_SNS'},(347.98,104.14),(67.2,82.6,90),'Brake-wire sense: 100k/10k, 32V -> 2.9V')
part('R23','R_10k',{'1':'BRK_SNS','2':'GND'},(358.14,104.14),(102.6,94.6,90))
part('C15','C_100n',{'1':'BRK_SNS','2':'GND'},(368.3,104.14),(104.3,94.6,90))

# ---- USB ------------------------------------------------------------------------
usb = {'A1':'GND','A12':'GND','B1':'GND','B12':'GND','A4':'VBUS','A9':'VBUS','B4':'VBUS','B9':'VBUS',
       'A5':'CC1','B5':'CC2','A6':'USB_DP','B6':'USB_DP','A7':'USB_DN','B7':'USB_DN','A8':NC,'B8':NC,'SH':'GND'}
part('J2','USBC',usb,(35.56,154.94),(64.4,92.0,-90),'Service port: firmware and configuration, lid off only')
part('R8','R_5k1',{'1':'CC1','2':'GND'},(68.58,157.48),(72.6,88.4,0))
part('R9','R_5k1',{'1':'CC2','2':'GND'},(78.74,157.48),(72.6,90.2,0))
part('C8','C_10u',{'1':'VBUS','2':'GND'},(99.06,157.48),(76.4,89.9,0))
part('D7','B5819W',{'1':'+12V','2':'VBUS'},(119.38,152.4),(80.8,89.9,180),
     'USB 5V into the 12V rail (buck input) for bench work; the SS54 keeps it out of the bike wiring')

# ---- MCU ------------------------------------------------------------------------
esp = {'1':'+3.3V','2':'EN','3':'VIN_SNS','4':'I2C_SDA','5':'I2C_SCL','6':'ACC_INT1','7':'HSS_SEN_IO','8':'IO9','9':'GND',
       '10':'LAMP_EN','11':'RXD0','12':'TXD0','13':'USB_DN','14':'USB_DP','15':'LAMP_ISNS','16':'IO2','17':'BRK_SNS','18':NC,'19':'GND'}
part('U2','ESP32',esp,(340.36,165.1),(98.7,79.0,-90),'Antenna at board edge, keep-out on both layers. Strapping: IO2 and IO8 pulled high, IO9 = BOOT')
part('C5','C_100n',{'1':'+3.3V','2':'GND'},(304.8,203.2),(104.6,67.6,90))
part('C20','C_10u',{'1':'+3.3V','2':'GND'},(314.96,203.2),(93.6,63.4,90))
part('R10','R_10k',{'1':'+3.3V','2':'EN'},(386.08,195.58),(102.9,67.6,-90),'EN RC 10k/1uF per Espressif')
part('C7','C_1u',{'1':'EN','2':'GND'},(396.24,203.2),(103.3,63.4,90))
part('SW2','SW',{'1':'EN','2':'GND'},(386.08,215.9),(83.4,94.6,0),'RESET')
part('SW1','SW',{'1':'IO9','2':'GND'},(363.22,215.9),(75.6,94.6,0),'BOOT on IO9 (hold during reset for ROM download)')
part('R32','R_10k',{'1':'+3.3V','2':'HSS_SEN_IO'},(355.6,195.58),(94.4,67.6,90),'IO8 strapping pull-up (must be high for ROM download)')
part('R33','R_10k',{'1':'+3.3V','2':'IO2'},(345.44,195.58),(101.9,90.4,90),'IO2 strapping pull-up; IO2 is otherwise unused')

# ---- accelerometer ---------------------------------------------------------------
# LGA-12 2x2 wired to suit both the Tokmas part (MC3479 register set, I2C 0x4C) and ST's LIS2DH12 (0x18):
# CS high = I2C, SA0/A6 low, pins 5/7/8 to GND (ST: GND/reserved, Tokmas: NC/VPP), pin 10 to VDD (ST VDD_IO, Tokmas NC)
part('U8','ACC',{'1':'I2C_SCL','2':'+3.3V','3':'GND','4':'I2C_SDA','5':'GND','6':'GND','7':'GND','8':'GND','9':'+3.3V',
                 '10':'+3.3V','11':NC,'12':'ACC_INT1'},(66.04,226.06),(98.6,63.4,0),
     'Tokmas LIS2DH12TR = MC3479-type registers, I2C 0x4C, INT1 set push-pull active-high by firmware')
part('C11','C_100n',{'1':'+3.3V','2':'GND'},(91.44,231.14),(101.2,63.4,90))
part('R18','R_4k7',{'1':'+3.3V','2':'I2C_SDA'},(111.76,223.52),(97.8,67.6,90))
part('R19','R_4k7',{'1':'+3.3V','2':'I2C_SCL'},(121.92,223.52),(96.1,67.6,90))

# ---- test points + holes ---------------------------------------------------------
# harness nets (+12V, GND, BRAKE) are probed on the J1 solder pads
for i,(net,xy) in enumerate([('RXD0',(93.6,91.6)),('TXD0',(96.4,91.6)),('GND',(93.6,95.0)),('+3.3V',(96.4,95.0))]):
    part('TP%d'%(i+1),'TP',{'1':net},(160.02+i*12.7,220.98),(xy[0],xy[1],0),net)
for i,xy in enumerate([(63.0,83.0),(89.8,95.5)]):
    part('H%d'%(i+1),'HOLE',{},(160.02+i*12.7,254.0),(xy[0],xy[1],0))

PWR_FLAGS = [('GND',(254.0,231.14)),('VIN_F',(264.16,231.14)),('+12V',(274.32,231.14)),('VBUS',(284.48,231.14)),('+3.3V',(294.64,231.14))]

NETCLASS = {
    'Power':  dict(nets=['VIN_RAW','VIN_F','+12V','BRAKE'], track=0.4, clearance=0.2),
    'Supply': dict(nets=['+3.3V','VBUS','SW','GND'], track=0.4, clearance=0.2),
}

BLOCKS = [  # schematic section titles: (text, x, y)
    ('INPUT PROTECTION: fuse, bidirectional TVS, series Schottky (reverse battery + brake-wire back-feed)', 20.32, 33.02),
    ('BUCK 12V -> 3.3V (TPS560430X, 1.1MHz, VOUT = 1.0V x (1 + 47k/20k))', 215.9, 33.02),
    ('LAMP DRIVER (VN7140AS) + SENSE', 330.2, 33.02),
    ('USB-C service port (5.1k CC pull-downs); VBUS -> 12V rail through B5819W', 20.32, 132.08),
    ('ESP32-C3-WROOM-02 (native USB on IO18/IO19)', 299.72, 132.08),
    ('ACCELEROMETER (Tokmas LIS2DH12TR, MC3479-type, I2C 0x4C)', 20.32, 205.74),
    ('TEST PADS / MOUNTING', 157.48, 205.74),
]
NOTES = [
    ('GPIO map: IO10 lamp enable | IO8 lamp-sense enable | IO3 lamp current ADC | IO1 brake-wire ADC | IO4 supply ADC | IO7 accel INT1 | IO5 SDA | IO6 SCL | IO18/19 USB | IO9 BOOT | IO2, IO0 spare', 20.32, 285.0),
    ('The bike brake switch also drives the BRAKE wire; AEGIS only ADDS light (engine braking). The bike brake light never depends on this board.', 20.32, 279.4),
    ('On USB power alone the 12V rail sits at ~4.6V: firmware must not drive the lamp unless VIN_SNS shows bike voltage.', 20.32, 273.8),
]
