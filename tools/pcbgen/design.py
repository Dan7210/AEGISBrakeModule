"""AEGIS rev 3 design data: every part, its nets, symbol, footprint and JLC/LCSC data.
Single source of truth for the schematic generator, the PCB generator and the JLC exports."""

# ---------------------------------------------------------------- part catalogue
# key -> (value, footprint, LCSC, MPN, manufacturer)
CAT = {
    'R_100k':  ('100k',  'Resistor_SMD:R_0805_2012Metric', 'C149504', '0805W8F1003T5E', 'UNI-ROYAL'),
    'R_10k':   ('10k',   'Resistor_SMD:R_0805_2012Metric', 'C17414',  '0805W8F1002T5E', 'UNI-ROYAL'),
    'R_1k':    ('1k',    'Resistor_SMD:R_0805_2012Metric', 'C17513',  '0805W8F1001T5E', 'UNI-ROYAL'),
    'R_200k':  ('200k',  'Resistor_SMD:R_0805_2012Metric', 'C17539',  '0805W8F2003T5E', 'UNI-ROYAL'),
    'R_15k':   ('15k',   'Resistor_SMD:R_0805_2012Metric', 'C17475',  '0805W8F1502T5E', 'UNI-ROYAL'),
    'R_100':   ('100',   'Resistor_SMD:R_0805_2012Metric', 'C17408',  '0805W8F1000T5E', 'UNI-ROYAL'),
    'R_5k1':   ('5.1k',  'Resistor_SMD:R_0805_2012Metric', 'C27834',  '0805W8F5101T5E', 'UNI-ROYAL'),
    'R_4k7':   ('4.7k',  'Resistor_SMD:R_0805_2012Metric', 'C17673',  '0805W8F4701T5E', 'UNI-ROYAL'),
    'R_1M':    ('1M',    'Resistor_SMD:R_0805_2012Metric', 'C17514',  '0805W8F1004T5E', 'UNI-ROYAL'),
    'R_51k':   ('51k',   'Resistor_SMD:R_0805_2012Metric', 'C17737',  '0805W8F5102T5E', 'UNI-ROYAL'),
    'R_0_DNP': ('0R DNP','Resistor_SMD:R_1206_3216Metric', '',        '',               ''),
    'C_100n':  ('100nF 50V', 'Capacitor_SMD:C_0805_2012Metric', 'C49678', 'CC0805KRX7R9BB104', 'YAGEO'),
    'C_1u':    ('1uF 50V',   'Capacitor_SMD:C_0805_2012Metric', 'C28323', 'CL21B105KBFNNNE', 'Samsung'),
    'C_10u':   ('10uF 25V',  'Capacitor_SMD:C_0805_2012Metric', 'C15850', 'CL21A106KAYNNNE', 'Samsung'),
    'C_22u':   ('22uF 25V',  'Capacitor_SMD:C_0805_2012Metric', 'C45783', 'CL21A226MAQNNNE', 'Samsung'),
    'C_10u50': ('10uF 50V',  'Capacitor_SMD:C_1206_3216Metric', 'C13585', 'CL31A106KBHNNNE', 'Samsung'),
    'LED_G':   ('Green',     'LED_SMD:LED_0805_2012Metric', 'C2297', 'KT-0805G', 'Hubei KENTO'),
    'FUSE':    ('2A 63V fast', 'Fuse:Fuse_1206_3216Metric', 'C3105', '0466002.NRHF', 'Littelfuse'),
    'TVS':     ('SMBJ20CA', 'Diode_SMD:D_SMB', 'C8832', 'SMBJ20CA', 'RUILON'),
    'L_12u':   ('12uH 1.5A', 'AEGIS:L_Sunlord_SWPA4020S', 'C96886', 'SWPA4020S120MT', 'Sunlord'),
    'SW':      ('TS-1187A', 'Button_Switch_SMD:SW_Push_1P1T_XKB_TS-1187A', 'C318884', 'TS-1187A-B-A-B', 'XKB'),
    'TERM':    ('DG301-5.0-02P', 'AEGIS:TerminalBlock_Degson_DG301-5.0-02P', 'C5371917', 'DG301-5.0-02P-12-00A(H)', 'DEGSON'),
    'USBC':    ('TYPE-C-31-M-12', 'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', 'C165948', 'TYPE-C-31-M-12', 'Korean Hroparts Elec'),
    'LM74502': ('LM74502DDFR', 'Package_TO_SOT_SMD:SOT-23-8', 'C3236215', 'LM74502DDFR', 'TI'),
    'AO4882':  ('AO4882', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'C477943', 'AO4882', 'AOS'),
    'BUCK':    ('TPS560430X3FDBVR', 'Package_TO_SOT_SMD:SOT-23-6', 'C2071721', 'TPS560430X3FDBVR', 'TI'),
    'HSS':     ('VN7140ASTR', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm', 'C443994', 'VN7140ASTR', 'STMicroelectronics'),
    'USBLC6':  ('USBLC6-2SC6', 'Package_TO_SOT_SMD:SOT-23-6', 'C7519', 'USBLC6-2SC6', 'ST'),
    'TLV758':  ('TLV75801PDRVR', 'Package_SON:WSON-6-1EP_2x2mm_P0.65mm_EP1x1.6mm', 'C2876308', 'TLV75801PDRVR', 'TI'),
    'TPS2116': ('TPS2116DRLR', 'Package_TO_SOT_SMD:SOT-583-8', 'C3235557', 'TPS2116DRLR', 'TI'),
    'ESP32':   ('ESP32-C3-WROOM-02-N4', 'RF_Module:ESP32-C3-WROOM-02', 'C2934560', 'ESP32-C3-WROOM-02-N4', 'Espressif'),
    'MMA8452Q':('MMA8452QR1', 'AEGIS:QFN-16_3x3mm_P0.5mm_MMA8452Q', 'C11360', 'MMA8452QR1', 'NXP'),
    'TP':      ('TP', 'AEGIS:TestPoint_Pad_D1.5mm', '', '', ''),
    'HOLE':    ('M3', 'MountingHole:MountingHole_3.2mm_M3', '', '', ''),
}

# symbol per catalogue key
SYM = {
    'R_100k':'Device:R','R_10k':'Device:R','R_1k':'Device:R','R_200k':'Device:R','R_15k':'Device:R',
    'R_100':'Device:R','R_5k1':'Device:R','R_4k7':'Device:R','R_1M':'Device:R','R_51k':'Device:R','R_0_DNP':'Device:R',
    'C_100n':'Device:C','C_1u':'Device:C','C_10u':'Device:C','C_22u':'Device:C','C_10u50':'Device:C',
    'LED_G':'Device:LED','FUSE':'Device:Fuse','TVS':'Device:D_TVS','L_12u':'Device:L','SW':'Switch:SW_Push',
    'TERM':'Connector:Screw_Terminal_01x02','USBC':'Connector:USB_C_Receptacle_USB2.0_16P',
    'LM74502':'AEGIS:LM74502','AO4882':'AEGIS:AO4882','BUCK':'AEGIS:TPS560430X3F','HSS':'AEGIS:VN7140AS',
    'USBLC6':'AEGIS:USBLC6-2SC6','TLV758':'AEGIS:TLV75801P','TPS2116':'AEGIS:TPS2116','ESP32':'RF_Module:ESP32-C3-WROOM-02',
    'MMA8452Q':'AEGIS:MMA8452Q','TP':'Connector:TestPoint','HOLE':'Mechanical:MountingHole',
}

# ---------------------------------------------------------------- parts
# (ref, catalogue key, {pin: net}, schematic (x,y), pcb (x,y,rot), note)
NC = None
P = []
def part(ref, key, pins, sch, pcb, note='', dnp=False):
    P.append(dict(ref=ref, key=key, pins=pins, sch=sch, pcb=pcb, note=note, dnp=dnp))

# ---- input + protection ------------------------------------------------------
part('J5','TERM',{'1':'VIN_RAW','2':'GND'},(30.48,55.88),(56.2,79.25,-90),
     'POWER: 1=+12V switched (ignition), 2=GND. Stacks with J6 into one 4-way block')
part('J6','TERM',{'1':'BRAKE','2':'GND'},(30.48,73.66),(56.2,89.25,-90),
     'BRAKE: 1=brake-lamp wire (shared with the bike brake switch), 2=GND')
part('F1','FUSE',{'1':'VIN_RAW','2':'VIN_F'},(50.8,50.8),(63.5,74.5,90))
part('D3','TVS',{'1':'VIN_F','2':'GND'},(63.5,58.42),(63.5,66.5,90),'Bidirectional: survives reverse battery, clamps <=32.4V')
part('C3','C_100n',{'1':'VIN_F','2':'GND'},(73.66,58.42),(73.9,81.4,0))
part('R1','R_200k',{'1':'VIN_F','2':'OV'},(83.82,58.42),(75.6,76.4,0))
part('R2','R_15k',{'1':'OV','2':'GND'},(83.82,73.66),(75.6,78.4,0))
part('U3','LM74502',{'1':'VIN_F','2':'GND','3':NC,'4':'VCAP','5':'VIN_F','6':'GATE','7':'OV','8':'SRC'},(109.22,63.5),(70,78,0))
part('C4','C_100n',{'1':'VCAP','2':'VIN_F'},(132.08,73.66),(70,81.4,0),'VCAP to VS, per LM74502 datasheet')
part('Q1','AO4882',{'1':'SRC','2':'GATE','3':'SRC','4':'GATE','5':'+12V','6':'+12V','7':'VIN_F','8':'VIN_F'},(160.02,63.5),(70,71,90),
     'Back-to-back N-FETs: Q1A blocks reverse battery, Q1B opens on overvoltage')
part('R16','R_0_DNP',{'1':'VIN_F','2':'+12V'},(160.02,40.64),(70,64.8,0),'DO NOT POPULATE - bypasses protection',dnp=True)
part('C18','C_10u50',{'1':'+12V','2':'GND'},(182.88,58.42),(76,64.4,90))
part('C19','C_100n',{'1':'+12V','2':'GND'},(193.04,58.42),(85.4,87,90))

# ---- buck 12V -> 3V3B ----------------------------------------------------------
part('C12','C_10u50',{'1':'+12V','2':'GND'},(226.06,58.42),(84.4,63,90))
part('C17','C_100n',{'1':'+12V','2':'GND'},(236.22,58.42),(87,66.8,0))
part('U4','BUCK',{'1':'CB','2':'GND','3':'+3V3B','4':'+12V','5':'+12V','6':'SW'},(259.08,63.5),(88,63,-90),
     'Fixed 3.3V version: FB connects straight to VOUT (no divider)')
part('C2','C_100n',{'1':'CB','2':'SW'},(281.94,48.26),(90.8,63,-90))
part('L1','L_12u',{'1':'SW','2':'+3V3B'},(292.1,60.96),(94.6,64.6,0))
part('C1','C_22u',{'1':'+3V3B','2':'GND'},(307.34,58.42),(99.2,63.4,0))
part('C13','C_22u',{'1':'+3V3B','2':'GND'},(317.5,58.42),(99.2,65.8,0))

# ---- lamp driver + sensing ---------------------------------------------------
part('U1','HSS',{'1':'HSS_IN','2':'HSS_SEN','3':'HSS_GND','4':'HSS_MS','5':'+12V','6':'BRAKE','7':'BRAKE','8':'+12V'},(355.6,63.5),(77,87,0),
     'ST VN7140AS protected high-side driver: 12A current limit, thermal/power limiting, MultiSense current feedback')
part('R31','R_10k',{'1':'LAMP_EN','2':'HSS_IN'},(330.2,48.26),(70.6,83.4,0),'Logic-pin protection resistor (ST recommendation)')
part('R30','R_10k',{'1':'HSS_SEN_IO','2':'HSS_SEN'},(330.2,58.42),(70.6,85.4,0))
part('R28','R_1k',{'1':'HSS_MS','2':'GND'},(381.0,88.9),(70.6,89.4,0),'MultiSense: V = I_lamp / 470 x 1k')
part('R29','R_10k',{'1':'HSS_MS','2':'LAMP_ISNS'},(391.16,81.28),(74.6,91.4,0))
part('C21','C_100n',{'1':'LAMP_ISNS','2':'GND'},(401.32,88.9),(110.4,98.6,90))
part('R27','R_100k',{'1':'LAMP_EN','2':'GND'},(320.04,48.26),(78.4,91.4,0),'Holds the lamp off while the ESP32 boots')
part('R5','R_100',{'1':'HSS_GND','2':'GND'},(381.0,73.66),(70.6,87.4,0),'GND network: <=120R keeps ground shift <0.6V (IS(on) 5mA max)')
part('D4','TVS',{'1':'BRAKE','2':'GND'},(337.82,78.74),(65.0,91.4,0),'Clamps transients on shared brake-lamp wire')
part('R7','R_1k',{'1':'LAMP_EN','2':'LED1_A'},(398.78,50.8),(71.6,94.2,0))
part('D1','LED_G',{'1':'GND','2':'LED1_A'},(398.78,66.04),(75.4,94.2,180),'Lit when AEGIS drives the lamp')
part('R22','R_100k',{'1':'BRAKE','2':'BRK_SNS'},(347.98,104.14),(66.4,84.4,90),'Brake-wire sense: 100k/10k, 32V -> 2.9V')
part('R23','R_10k',{'1':'BRK_SNS','2':'GND'},(358.14,104.14),(114.8,98.6,90))
part('C15','C_100n',{'1':'BRK_SNS','2':'GND'},(368.3,104.14),(117.0,98.6,90))
part('R24','R_100k',{'1':'+12V','2':'VIN_SNS'},(383.54,104.14),(86,81.4,90),'Supply sense: detects charging-system faults')
part('R25','R_10k',{'1':'VIN_SNS','2':'GND'},(393.7,104.14),(119.2,98.6,90))
part('C16','C_100n',{'1':'VIN_SNS','2':'GND'},(403.86,104.14),(121.4,98.6,90))

# ---- USB ------------------------------------------------------------------------
usb = {'A1':'GND','A12':'GND','B1':'GND','B12':'GND','A4':'VBUS','A9':'VBUS','B4':'VBUS','B9':'VBUS',
       'A5':'CC1','B5':'CC2','A6':'USB_DP','B6':'USB_DP','A7':'USB_DN','B7':'USB_DN','A8':NC,'B8':NC,'SH':'GND'}
part('J2','USBC',usb,(35.56,154.94),(57,101.145,-90))
part('R8','R_5k1',{'1':'CC1','2':'GND'},(68.58,157.48),(62.6,107.6,0))
part('R9','R_5k1',{'1':'CC2','2':'GND'},(78.74,157.48),(62.8,94.75,0))
part('U5','USBLC6',{'1':'USB_DP','2':'GND','3':'USB_DN','4':'USB_DN','5':'VBUS','6':'USB_DP'},(106.68,152.4),(65.4,101.1,90))
part('U6','TLV758',{'1':'+3V3U','2':'LDO_FB','3':'GND','4':'VBUS','5':NC,'6':'VBUS','7':'GND'},(152.4,152.4),(73,104.4,0),
     'VOUT = 0.55V x (1 + R11/R12) = 3.30V')
part('C8','C_10u',{'1':'VBUS','2':'GND'},(129.54,157.48),(69.4,104.4,90))
part('C9','C_10u',{'1':'+3V3U','2':'GND'},(175.26,157.48),(76.4,104.4,90))
part('R11','R_1M',{'1':'+3V3U','2':'LDO_FB'},(185.42,149.86),(73,107.6,0))
part('R12','R_200k',{'1':'LDO_FB','2':'GND'},(185.42,165.1),(73,100.8,0))

# ---- power mux ------------------------------------------------------------------
part('U7','TPS2116',{'1':'GND','2':'+3.3V','3':'+3V3B','4':'PR1','5':'+3V3B','6':'+3V3U','7':'+3.3V','8':'PWR_ST'},(236.22,152.4),(104,74,0),
     'Priority mux: 3V3B (buck) preferred, USB 3V3U as fallback')
part('R14','R_100k',{'1':'+3V3B','2':'PR1'},(205.74,149.86),(100.6,72.6,90),'PR1 = 1.11V at 3.3V; hands over to USB below ~2.6-3.0V')
part('R15','R_51k',{'1':'PR1','2':'GND'},(205.74,165.1),(100.6,76.4,90))
part('R26','R_100k',{'1':'+3.3V','2':'PWR_ST'},(264.16,149.86),(107.4,72.6,90))
part('C6','C_10u',{'1':'+3.3V','2':'GND'},(274.32,157.48),(104,70.4,0))
part('R13','R_1k',{'1':'+3.3V','2':'LED2_A'},(289.56,149.86),(104,66.4,0))
part('D2','LED_G',{'1':'GND','2':'LED2_A'},(289.56,165.1),(107.8,66.4,180),'3.3V power')

# ---- MCU ------------------------------------------------------------------------
esp = {'1':'+3.3V','2':'EN','3':'PWR_ST','4':'I2C_SDA','5':'I2C_SCL','6':'ACC_INT1','7':'HSS_SEN_IO','8':'IO9','9':'GND',
       '10':'LAMP_EN','11':'RXD0','12':'TXD0','13':'USB_DN','14':'USB_DP','15':'LAMP_ISNS','16':'IO2','17':'BRK_SNS','18':'VIN_SNS','19':'GND'}
part('U2','ESP32',esp,(340.36,165.1),(115.7,85.5,-90),'Antenna at board edge, keep-out on both layers. Strapping: IO2 and IO8 pulled high, IO9 = BOOT')
part('C5','C_100n',{'1':'+3.3V','2':'GND'},(304.8,203.2),(121.4,72.4,90))
part('C20','C_10u',{'1':'+3.3V','2':'GND'},(314.96,203.2),(114.8,72.4,90))
part('R10','R_10k',{'1':'+3.3V','2':'EN'},(386.08,195.58),(119.2,72.4,90),'EN RC 10k/1uF per Espressif')
part('C7','C_1u',{'1':'EN','2':'GND'},(396.24,203.2),(117.0,72.4,90))
part('SW2','SW',{'1':'EN','2':'GND'},(386.08,215.9),(121.6,104.8,0),'RESET')
part('SW1','SW',{'1':'IO9','2':'GND'},(363.22,215.9),(112.4,104.8,0),'BOOT on IO9 (hold during reset for ROM download)')
part('R32','R_10k',{'1':'+3.3V','2':'HSS_SEN_IO'},(355.6,195.58),(112.6,72.4,90),'IO8 strapping pull-up (must be high for ROM download)')
part('R33','R_10k',{'1':'+3.3V','2':'IO2'},(345.44,195.58),(112.6,98.6,90),'IO2 strapping pull-up; IO2 is otherwise unused')

# ---- accelerometer ---------------------------------------------------------------
part('U8','MMA8452Q',{'1':'+3.3V','2':'ACC_BYP','3':NC,'4':'I2C_SCL','5':'GND','6':'I2C_SDA','7':'GND','8':NC,'9':NC,'10':'GND',
                       '11':'ACC_INT1','12':'GND','13':NC,'14':'+3.3V','15':NC,'16':NC},(66.04,226.06),(98.0,100.0,0),
     'I2C address 0x1C (SA0=GND). INT1 to IO7, INT2 unused. Pin 3 is do-not-connect')
part('C22','C_100n',{'1':'ACC_BYP','2':'GND'},(132.08,231.14),(98.0,103.6,0),'MMA8452Q BYP capacitor (75-470nF)')
part('C11','C_100n',{'1':'+3.3V','2':'GND'},(91.44,231.14),(98,96.8,0))
part('C14','C_10u',{'1':'+3.3V','2':'GND'},(101.6,231.14),(94.8,100,90))
part('R18','R_4k7',{'1':'+3.3V','2':'I2C_SDA'},(111.76,223.52),(101.6,99,90))
part('R19','R_4k7',{'1':'+3.3V','2':'I2C_SCL'},(121.92,223.52),(103.6,99,90))

# ---- test points + holes ---------------------------------------------------------
for i,(net,xy) in enumerate([('VIN_F',(66,113.0)),('+12V',(70,113.0)),('+3V3B',(74,113.0)),('+3V3U',(78,113.0)),
                            ('+3.3V',(82,113.0)),('GND',(86,113.0)),('TXD0',(90,113.0)),('RXD0',(94,113.0)),('BRAKE',(98,113.0))]):
    part('TP%d'%(i+1),'TP',{'1':net},(160.02+i*12.7,220.98),(xy[0],xy[1],0),net)
for i,xy in enumerate([(57.2,59.1),(124.2,59.1),(57.1,111.9),(124.1,111.9)]):
    part('H%d'%(i+1),'HOLE',{},(160.02+i*12.7,254.0),(xy[0],xy[1],0))

PWR_FLAGS = [('GND',(254.0,231.14)),('VIN_F',(264.16,231.14)),('+12V',(274.32,231.14)),('VBUS',(284.48,231.14)),('+3V3B',(294.64,231.14))]

NETCLASS = {
    'Power':  dict(nets=['VIN_RAW','VIN_F','+12V','BRAKE'], track=0.4, clearance=0.2),
    'Supply': dict(nets=['+3V3B','+3.3V','+3V3U','VBUS','SW','GND'], track=0.4, clearance=0.2),
}

BLOCKS = [  # schematic section titles: (text, x, y)
    ('INPUT PROTECTION: fuse, bidirectional TVS, reverse-battery + overvoltage cutoff (OV = 1.25V x 215k/15k = 17.9V nom.)', 20.32, 33.02),
    ('BUCK 12V -> 3.3V (TPS560430X3F, 1.1MHz FPWM, fixed 3.3V)', 215.9, 33.02),
    ('LAMP DRIVER (VN7140AS high-side switch on the shared brake wire) + ADC sense', 330.2, 33.02),
    ('USB-C (5.1k CC pull-downs, ESD) + 5V -> 3.3V LDO', 20.32, 132.08),
    ('3V3 PRIORITY MUX', 200.66, 132.08),
    ('ESP32-C3-WROOM-02 (native USB on IO18/IO19)', 299.72, 132.08),
    ('ACCELEROMETER (MMA8452Q, I2C 0x1C)', 20.32, 205.74),
    ('TEST PADS / MOUNTING', 157.48, 205.74),
]
NOTES = [
    ('GPIO map: IO10 lamp enable | IO8 lamp-sense enable | IO3 lamp current ADC | IO1 brake-wire ADC | IO0 supply ADC | IO7 accel INT1 | IO4 mux status (low = on USB) | IO5 SDA | IO6 SCL | IO18/19 USB | IO9 BOOT | IO2 spare', 20.32, 285.0),
    ('The bike brake switch also drives the BRAKE wire; AEGIS only ADDS light (engine braking). The bike brake light never depends on this board.', 20.32, 279.4),
    ('R16 is a do-not-populate bypass of the protection FETs. Never fit it on a board used on a vehicle.', 20.32, 273.8),
]
