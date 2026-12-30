"""Bill of materials: each part only once. Prices and stock read on jlcpcb.com on 30 December 2026."""
from common import Part as P

R, C6, C8 = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_0805_2012Metric"


def _r(v, mpn, lcsc):
    return P(v, mpn, "UNI-ROYAL", lcsc, "Device:R", R, .5, .0015, "Basic")


R0, R22, R47 = _r("0", "0603WAF0000T5E", "C21189"), _r("22", "0603WAF220JT5E", "C23345"), _r("47", "0603WAF470JT5E", "C23182")
R470, R5k1, R10k = _r("470", "0603WAF4700T5E", "C23179"), _r("5.1k", "0603WAF5101T5E", "C23186"), _r("10k", "0603WAF1002T5E", "C25804")
R15k, R22k, R100k = _r("15k 1%", "0603WAF1502T5E", "C22809"), _r("22k 1%", "0603WAF2202T5E", "C31850"), _r("100k 1%", "0603WAF1003T5E", "C25803")
R220k = _r("220k 1%", "0603WAF2203T5E", "C22961")
C220p = P("220pF C0G", "CC0603JRNPO9BN221", "YAGEO", "C106210", "Device:C", C6, .8, .0063, "Extended")
C100n = P("100nF 50V", "CC0603KRX7R9BB104", "YAGEO", "C14663", "Device:C", C6, .8, .0042, "Basic")
C1u = P("1uF 50V", "CL10A105KB8NNNC", "Samsung Electro-Mechanics", "C15849", "Device:C", C6, .8, .0087, "Basic")
C22u = P("22uF 25V", "CL21A226MAQNNNE", "Samsung Electro-Mechanics", "C45783", "Device:C", C8, 1.25, .0474, "Basic")
C220u = P("220uF 10V", "RVT220UF10V67RV0037", "KNSCHA", "C2833309", "Device:C_Polarized", "Capacitor_SMD:CP_Elec_6.3x5.4", 5.4, .0391, "Extended")

MODULE = P("ESP32-S31-WROOM-1-N16R16V", "ESP32-S31-WROOM-1-N16R16V", "Espressif Systems", "C55371224", "h-buddy:ESP32-S31-WROOM-1", "h-buddy:ESP32-S31-WROOM-1", 3.25, 8.43, "Extended")
USB = P("TYPE-C-31-M-12", "TYPE-C-31-M-12", "Korean Hroparts Elec", "C165948", "Connector:USB_C_Receptacle_USB2.0_16P", "h-buddy:USB_C_TYPE-C-31-M-12", 3.26, .1866, "Extended")
ESD = P("USBLC6-2SC6", "USBLC6-2SC6", "STMicroelectronics", "C7519", "Power_Protection:USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", 1.45, .1661, "Extended")
CURRENT_LIMIT = P("TPS2553DBVR", "TPS2553DBVR", "Texas Instruments", "C55266", "h-buddy:TPS2553DBV", "Package_TO_SOT_SMD:SOT-23-6", 1.45, .5392, "Extended")
BUCK = P("TLV62569DBVR", "TLV62569DBVR", "Texas Instruments", "C141836", "Regulator_Switching:TLV62569DBV", "Package_TO_SOT_SMD:SOT-23-5", 1.45, .0816, "Extended")
INDUCTOR = P("2.2uH 3.2A", "FNR4030S2R2MT", "Changjiang Microelectronics Tech", "C167869", "Device:L", "Inductor_SMD:L_Changjiang_FNR4030S", 3.0, .0541, "Extended")
AMP = P("MAX98357AETE+T", "MAX98357AETE+T", "Analog Devices", "C910544", "h-buddy:MAX98357A", "h-buddy:TQFN-16_MAX98357A", .8, 1.2679, "Extended")
FERRITE = P("220R 2A", "BLM21PG221SN1D", "Murata Electronics", "C85840", "Device:FerriteBead", "Inductor_SMD:L_0805_2012Metric", 1.05, .0286, "Extended")
TVS = P("SMF5.0A", "SMF5.0A", "MDD", "C193402", "Diode:SMF5V0A", "Diode_SMD:D_SMF", 1.1, .0282, "Extended")
LED = P("red", "KT-0603R", "Hubei KENTO Elec", "C2286", "Device:LED", "LED_SMD:LED_0603_1608Metric", .8, .006, "Basic")
IDC = P("BH254VS-10P", "BH254VS-10P", "XFCN", "C492446", "Connector_Generic:Conn_02x05_Odd_Even", "h-buddy:IDC_BH254VS-10P", 10.5, .1443, "Extended")
PH2 = P("S2B-PH-SM4-TB", "S2B-PH-SM4-TB(LF)(SN)", "JST", "C295747", "Connector_Generic_MountingPin:Conn_01x02_MountingPin", "h-buddy:JST_PH_2", 5.5, .2031, "Extended")
UART = P("PZ2.54-1x6P", "HX PZ2.54-1x6P TP-YQ", "hanxia", "C41417363", "Connector_Generic:Conn_01x06", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical_SMD_Pin1Right", 8.6, .0775, "Extended")
TACT = P("TS-1187A-B-A-B", "TS-1187A-B-A-B", "XKB Connection", "C318884", "Switch:SW_Push", "h-buddy:Button_TS-1187A", 1.5, .0197, "Basic")

MIC = P("IM73D122V01", "IM73D122V01XTMA1", "Infineon Technologies", "C5563886", "h-buddy:IM73D122V01", "h-buddy:Infineon_PG-LLGA-5", 1.2, 2.5472, "Extended")
LDO = P("ME6211C33M5G-N", "ME6211C33M5G-N", "MICRONE", "C82942", "Regulator_Linear:ME6211C33M5", "Package_TO_SOT_SMD:SOT-23-5", 1.25, .054, "Extended")
LEVEL_SHIFTER = P("SN74LV1T34DBVR", "SN74LV1T34DBVR", "Texas Instruments", "C100024", "Logic_LevelTranslator:SN74LV1T34DBV", "Package_TO_SOT_SMD:SOT-23-5", 1.45, .2223, "Extended")
RGB_LED = P("SK6812MINI-E", "SK6812MINI-E", "OPSCO Optoelectronics", "C5149201", "LED:SK6812MINI-E", "LED_SMD:LED_SK6812MINI-E_3.2x2.8mm_P1.5mm_ReverseMount", 1.0, .0804, "Extended")
BUTTON = P("B3F-4000", "B3F-4000", "Omron", "C87494", "Switch:SW_Push", "h-buddy:Button_B3F-4000", 4.3, .2018, "Extended", True)

TEST_PAD = P("test", symbol="Connector:TestPoint", footprint="TestPoint:TestPoint_Pad_D1.5mm", category="Mechanical")
FIDUCIAL = P("fiducial", symbol="Mechanical:Fiducial", footprint="Fiducial:Fiducial_1mm_Mask2mm", category="Mechanical")
HOLE27 = P("hole 2.7", symbol="Mechanical:MountingHole", footprint="MountingHole:MountingHole_2.7mm_M2.5", category="Mechanical")
HOLE22 = P("hole 2.2", symbol="Mechanical:MountingHole", footprint="MountingHole:MountingHole_2.2mm_M2", category="Mechanical")
