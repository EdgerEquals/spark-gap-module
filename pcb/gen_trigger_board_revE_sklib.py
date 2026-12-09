from collections import defaultdict
from skidl import Pin, Part, Alias, SchLib, SKIDL, TEMPLATE

from skidl.pin import pin_types

SKIDL_lib_version = '0.0.1'

gen_trigger_board_revE = SchLib(tool=SKIDL).add_parts(*[
        Part(**{ 'name':'C', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'C'}), 'ref_prefix':'C', 'fplist':[''], 'footprint':'Capacitor_SMD:C_1812_4532Metric', 'keywords':'cap capacitor', 'description':'', 'datasheet':'~', 'pins':[
            Pin(num='1',name='~',func=pin_types.PASSIVE,unit=1),
            Pin(num='2',name='~',func=pin_types.PASSIVE,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'Conn_01x08', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'Conn_01x08'}), 'ref_prefix':'J', 'fplist':[''], 'footprint':'Connector_JST:JST_PH_B8B-PH-K_1x08_P2.00mm_Vertical', 'keywords':'connector', 'description':'', 'datasheet':'~', 'pins':[
            Pin(num='1',name='Pin_1',func=pin_types.PASSIVE,unit=1),
            Pin(num='2',name='Pin_2',func=pin_types.PASSIVE,unit=1),
            Pin(num='3',name='Pin_3',func=pin_types.PASSIVE,unit=1),
            Pin(num='4',name='Pin_4',func=pin_types.PASSIVE,unit=1),
            Pin(num='5',name='Pin_5',func=pin_types.PASSIVE,unit=1),
            Pin(num='6',name='Pin_6',func=pin_types.PASSIVE,unit=1),
            Pin(num='7',name='Pin_7',func=pin_types.PASSIVE,unit=1),
            Pin(num='8',name='Pin_8',func=pin_types.PASSIVE,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'R', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'R'}), 'ref_prefix':'R', 'fplist':[''], 'footprint':'Resistor_SMD:R_0603_1608Metric', 'keywords':'R res resistor', 'description':'', 'datasheet':'~', 'pins':[
            Pin(num='1',name='~',func=pin_types.PASSIVE,unit=1),
            Pin(num='2',name='~',func=pin_types.PASSIVE,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'MCP1792x-3302xCB', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'MCP1792x-3302xCB'}), 'ref_prefix':'U', 'fplist':['Package_TO_SOT_SMD:SOT-23', 'Package_TO_SOT_SMD:SOT-23'], 'footprint':'Package_TO_SOT_SMD:SOT-23', 'keywords':'regulator linear ldo', 'description':'', 'datasheet':'https://ww1.microchip.com/downloads/aemDocuments/documents/APID/ProductDocuments/DataSheets/MCP1792-Family-Data-Sheet-DS20006229D.pdf', 'pins':[
            Pin(num='1',name='GND',func=pin_types.PWRIN,unit=1),
            Pin(num='2',name='VO',func=pin_types.PWROUT,unit=1),
            Pin(num='3',name='VI',func=pin_types.PWRIN,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'LMV331', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'LMV331'}), 'ref_prefix':'U', 'fplist':[''], 'footprint':'Package_TO_SOT_SMD:SOT-23-5', 'keywords':'single comparator', 'description':'', 'datasheet':'http://www.ti.com/lit/ds/symlink/lmv331.pdf', 'pins':[
            Pin(num='1',name='+',func=pin_types.INPUT,unit=1),
            Pin(num='2',name='V-',func=pin_types.PWRIN,unit=1),
            Pin(num='3',name='-',func=pin_types.INPUT,unit=1),
            Pin(num='4',name='~',func=pin_types.OPENCOLL,unit=1),
            Pin(num='5',name='V+',func=pin_types.PWRIN,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'74LVC1G06', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'74LVC1G06'}), 'ref_prefix':'U', 'fplist':[''], 'footprint':'Package_TO_SOT_SMD:SOT-23-5', 'keywords':'Single Gate NOT LVC CMOS Open Drain', 'description':'', 'datasheet':'http://www.ti.com/lit/sg/scyt129e/scyt129e.pdf', 'pins':[
            Pin(num='2',name='~',func=pin_types.INPUT,unit=1),
            Pin(num='3',name='GND',func=pin_types.PWRIN,unit=1),
            Pin(num='4',name='~',func=pin_types.OPENCOLL,unit=1),
            Pin(num='5',name='VCC',func=pin_types.PWRIN,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'74LVC1G08', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'74LVC1G08'}), 'ref_prefix':'U', 'fplist':[''], 'footprint':'Package_TO_SOT_SMD:SOT-23-5', 'keywords':'Single Gate AND LVC CMOS', 'description':'', 'datasheet':'https://www.ti.com/lit/ds/symlink/sn74lvc1g08.pdf', 'pins':[
            Pin(num='1',name='~',func=pin_types.INPUT,unit=1),
            Pin(num='2',name='~',func=pin_types.INPUT,unit=1),
            Pin(num='3',name='GND',func=pin_types.PWRIN,unit=1),
            Pin(num='4',name='~',func=pin_types.OUTPUT,unit=1),
            Pin(num='5',name='VCC',func=pin_types.PWRIN,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'74LVC1G00', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'74LVC1G00'}), 'ref_prefix':'U', 'fplist':[''], 'footprint':'Package_TO_SOT_SMD:SOT-23-5', 'keywords':'Single Gate NAND LVC CMOS', 'description':'', 'datasheet':'https://www.ti.com/lit/ds/symlink/sn74lvc1g00.pdf', 'pins':[
            Pin(num='1',name='~',func=pin_types.INPUT,unit=1),
            Pin(num='2',name='~',func=pin_types.INPUT,unit=1),
            Pin(num='3',name='GND',func=pin_types.PWRIN,unit=1),
            Pin(num='4',name='~',func=pin_types.OUTPUT,unit=1),
            Pin(num='5',name='VCC',func=pin_types.PWRIN,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'74LVC1G74', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'74LVC1G74'}), 'ref_prefix':'U', 'fplist':None, 'footprint':'Package_SO:SSOP-8_2.95x2.8mm_P0.65mm', 'keywords':None, 'description':'', 'datasheet':None, 'pins':[
            Pin(num='1',name='CLK',func=pin_types.PASSIVE),
            Pin(num='2',name='D',func=pin_types.PASSIVE),
            Pin(num='3',name='~Q',func=pin_types.PASSIVE),
            Pin(num='4',name='GND',func=pin_types.PASSIVE),
            Pin(num='5',name='Q',func=pin_types.PASSIVE),
            Pin(num='6',name='~CLR',func=pin_types.PASSIVE),
            Pin(num='7',name='~PRE',func=pin_types.PASSIVE),
            Pin(num='8',name='VCC',func=pin_types.PASSIVE)] }),
        Part(**{ 'name':'74LVC1G123', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'74LVC1G123'}), 'ref_prefix':'U', 'fplist':[''], 'footprint':'Package_SO:SSOP-8_2.95x2.8mm_P0.65mm', 'keywords':'Single Mono Multivibrator CMOS', 'description':'', 'datasheet':'http://www.ti.com/lit/ds/symlink/sn74lvc1g123.pdf', 'pins':[
            Pin(num='1',name='~{A}',func=pin_types.INPUT,unit=1),
            Pin(num='2',name='B',func=pin_types.INPUT,unit=1),
            Pin(num='3',name='~{CLR}',func=pin_types.INPUT,unit=1),
            Pin(num='5',name='Q',func=pin_types.OUTPUT,unit=1),
            Pin(num='6',name='Cext',func=pin_types.INPUT,unit=1),
            Pin(num='7',name='RCext',func=pin_types.INPUT,unit=1),
            Pin(num='4',name='GND',func=pin_types.PWRIN,unit=2),
            Pin(num='8',name='VCC',func=pin_types.PWRIN,unit=2)], 'unit_defs':[{'label': 'uA', 'num': 1, 'pin_nums': ['7', '5', '2', '6', '3', '1']},{'label': 'uB', 'num': 2, 'pin_nums': ['8', '4']}] }),
        Part(**{ 'name':'TLV3202', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'TLV3202'}), 'ref_prefix':'U', 'fplist':None, 'footprint':'Package_SO:VSSOP-8_3.0x3.0mm_P0.65mm', 'keywords':None, 'description':'', 'datasheet':None, 'pins':[
            Pin(num='1',name='OUTA',func=pin_types.PASSIVE),
            Pin(num='2',name='INA-',func=pin_types.PASSIVE),
            Pin(num='3',name='INA+',func=pin_types.PASSIVE),
            Pin(num='4',name='V-',func=pin_types.PASSIVE),
            Pin(num='5',name='INB+',func=pin_types.PASSIVE),
            Pin(num='6',name='INB-',func=pin_types.PASSIVE),
            Pin(num='7',name='OUTB',func=pin_types.PASSIVE),
            Pin(num='8',name='V+',func=pin_types.PASSIVE)] }),
        Part(**{ 'name':'74LVC2G14', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'74LVC2G14'}), 'ref_prefix':'U', 'fplist':[''], 'footprint':'Package_TO_SOT_SMD:SOT-23-6', 'keywords':'Dual Gate NOT Schmitt LVC CMOS', 'description':'', 'datasheet':'https://www.ti.com/lit/ds/symlink/sn74lvc2g14.pdf', 'pins':[
            Pin(num='1',name='~',func=pin_types.INPUT,unit=1),
            Pin(num='6',name='~',func=pin_types.OUTPUT,unit=1),
            Pin(num='3',name='~',func=pin_types.INPUT,unit=2),
            Pin(num='4',name='~',func=pin_types.OUTPUT,unit=2),
            Pin(num='2',name='GND',func=pin_types.PWRIN,unit=3),
            Pin(num='5',name='VCC',func=pin_types.PWRIN,unit=3)], 'unit_defs':[{'label': 'uA', 'num': 1, 'pin_nums': ['1', '6']},{'label': 'uB', 'num': 2, 'pin_nums': ['3', '4']},{'label': 'uC', 'num': 3, 'pin_nums': ['5', '2']}] }),
        Part(**{ 'name':'74LVC1G32', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'74LVC1G32'}), 'ref_prefix':'U', 'fplist':[''], 'footprint':'Package_TO_SOT_SMD:SOT-23-5', 'keywords':'Single Gate OR LVC CMOS', 'description':'', 'datasheet':'http://www.ti.com/lit/sg/scyt129e/scyt129e.pdf', 'pins':[
            Pin(num='1',name='~',func=pin_types.INPUT,unit=1),
            Pin(num='2',name='~',func=pin_types.INPUT,unit=1),
            Pin(num='3',name='GND',func=pin_types.PWRIN,unit=1),
            Pin(num='4',name='~',func=pin_types.OUTPUT,unit=1),
            Pin(num='5',name='VCC',func=pin_types.PWRIN,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'4017', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'4017'}), 'ref_prefix':'U', 'fplist':[''], 'footprint':'Package_SO:SOIC-16_3.9x9.9mm_P1.27mm', 'keywords':'CNT CNT10', 'description':'', 'datasheet':'http://www.intersil.com/content/dam/Intersil/documents/cd40/cd4017bms-22bms.pdf', 'pins':[
            Pin(num='1',name='Q5',func=pin_types.OUTPUT,unit=1),
            Pin(num='10',name='Q4',func=pin_types.OUTPUT,unit=1),
            Pin(num='11',name='Q9',func=pin_types.OUTPUT,unit=1),
            Pin(num='12',name='Cout',func=pin_types.OUTPUT,unit=1),
            Pin(num='13',name='CKEN',func=pin_types.INPUT,unit=1),
            Pin(num='14',name='CLK',func=pin_types.INPUT,unit=1),
            Pin(num='15',name='Reset',func=pin_types.INPUT,unit=1),
            Pin(num='16',name='VDD',func=pin_types.PWRIN,unit=1),
            Pin(num='2',name='Q1',func=pin_types.OUTPUT,unit=1),
            Pin(num='3',name='Q0',func=pin_types.OUTPUT,unit=1),
            Pin(num='4',name='Q2',func=pin_types.OUTPUT,unit=1),
            Pin(num='5',name='Q6',func=pin_types.OUTPUT,unit=1),
            Pin(num='6',name='Q7',func=pin_types.OUTPUT,unit=1),
            Pin(num='7',name='Q3',func=pin_types.OUTPUT,unit=1),
            Pin(num='8',name='VSS',func=pin_types.PWRIN,unit=1),
            Pin(num='9',name='Q8',func=pin_types.OUTPUT,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'UCC27517A', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'UCC27517A'}), 'ref_prefix':'U', 'fplist':None, 'footprint':'Package_TO_SOT_SMD:SOT-23-5', 'keywords':None, 'description':'', 'datasheet':None, 'pins':[
            Pin(num='1',name='VDD',func=pin_types.PASSIVE),
            Pin(num='2',name='GND',func=pin_types.PASSIVE),
            Pin(num='3',name='IN+',func=pin_types.PASSIVE),
            Pin(num='4',name='IN-',func=pin_types.PASSIVE),
            Pin(num='5',name='OUT',func=pin_types.PASSIVE)] }),
        Part(**{ 'name':'L', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'L'}), 'ref_prefix':'L', 'fplist':[''], 'footprint':'SparkGap:L_Coilcraft_MSS1278', 'keywords':'inductor choke coil reactor magnetic', 'description':'', 'datasheet':'~', 'pins':[
            Pin(num='1',name='1',func=pin_types.PASSIVE,unit=1),
            Pin(num='2',name='2',func=pin_types.PASSIVE,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'Q_NMOS_GDS', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'Q_NMOS_GDS'}), 'ref_prefix':'Q', 'fplist':[''], 'footprint':'Package_TO_SOT_SMD:TO-252-2', 'keywords':'transistor NMOS N-MOS N-MOSFET', 'description':'', 'datasheet':'~', 'pins':[
            Pin(num='1',name='G',func=pin_types.INPUT,unit=1),
            Pin(num='2',name='D',func=pin_types.PASSIVE,unit=1),
            Pin(num='3',name='S',func=pin_types.PASSIVE,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'D', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'D'}), 'ref_prefix':'D', 'fplist':[''], 'footprint':'Diode_SMD:D_SMA', 'keywords':'diode', 'description':'', 'datasheet':'~', 'pins':[
            Pin(num='1',name='K',func=pin_types.PASSIVE,unit=1),
            Pin(num='2',name='A',func=pin_types.PASSIVE,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'ZS1052', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'ZS1052'}), 'ref_prefix':'T', 'fplist':None, 'footprint':'SparkGap:ZS1052_AC_HVDIODE', 'keywords':None, 'description':'', 'datasheet':None, 'pins':[
            Pin(num='1',name='COM',func=pin_types.PASSIVE),
            Pin(num='2',name='HV',func=pin_types.PASSIVE),
            Pin(num='3',name='PRI',func=pin_types.PASSIVE)] }),
        Part(**{ 'name':'TestPoint', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'TestPoint'}), 'ref_prefix':'TP', 'fplist':[''], 'footprint':'SparkGap:SEAT_12mm_soldered', 'keywords':'test point tp', 'description':'', 'datasheet':'~', 'pins':[
            Pin(num='1',name='1',func=pin_types.PASSIVE,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'MountingHole', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'MountingHole'}), 'ref_prefix':'H', 'fplist':[''], 'footprint':'SparkGap:PORT_3mm_NPTH', 'keywords':'mounting hole', 'description':'', 'datasheet':'~' }),
        Part(**{ 'name':'STM32G031F8Px', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'STM32G031F8Px'}), 'ref_prefix':'U', 'fplist':['Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm', 'Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm'], 'footprint':'Package_SO:TSSOP-20_4.4x6.5mm_P0.65mm', 'keywords':'Arm Cortex-M0+ STM32G0 STM32G0x1', 'description':'', 'datasheet':'https://www.st.com/resource/en/datasheet/stm32g031f8.pdf', 'pins':[
            Pin(num='1',name='PB7/PB8',func=pin_types.BIDIR,unit=1),
            Pin(num='10',name='PA3',func=pin_types.BIDIR,unit=1),
            Pin(num='11',name='PA4',func=pin_types.BIDIR,unit=1),
            Pin(num='12',name='PA5',func=pin_types.BIDIR,unit=1),
            Pin(num='13',name='PA6',func=pin_types.BIDIR,unit=1),
            Pin(num='14',name='PA7',func=pin_types.BIDIR,unit=1),
            Pin(num='15',name='PB0/PB1/PB2/PA8',func=pin_types.BIDIR,unit=1),
            Pin(num='16',name='PA11/PA9',func=pin_types.BIDIR,unit=1),
            Pin(num='17',name='PA12/PA10',func=pin_types.BIDIR,unit=1),
            Pin(num='18',name='PA13',func=pin_types.BIDIR,unit=1),
            Pin(num='19',name='PA14/PA15',func=pin_types.BIDIR,unit=1),
            Pin(num='2',name='PC14/PB9',func=pin_types.BIDIR,unit=1),
            Pin(num='20',name='PB3/PB4/PB5/PB6',func=pin_types.BIDIR,unit=1),
            Pin(num='3',name='PC15',func=pin_types.BIDIR,unit=1),
            Pin(num='4',name='VDD',func=pin_types.PWRIN,unit=1),
            Pin(num='5',name='VSS',func=pin_types.PWRIN,unit=1),
            Pin(num='6',name='PF2',func=pin_types.BIDIR,unit=1),
            Pin(num='7',name='PA0',func=pin_types.BIDIR,unit=1),
            Pin(num='8',name='PA1',func=pin_types.BIDIR,unit=1),
            Pin(num='9',name='PA2',func=pin_types.BIDIR,unit=1)], 'unit_defs':[] }),
        Part(**{ 'name':'BAV99', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'BAV99'}), 'ref_prefix':'D', 'fplist':None, 'footprint':'Package_TO_SOT_SMD:SOT-23', 'keywords':None, 'description':'', 'datasheet':None, 'pins':[
            Pin(num='1',name='A',func=pin_types.PASSIVE),
            Pin(num='2',name='K',func=pin_types.PASSIVE),
            Pin(num='3',name='COM',func=pin_types.PASSIVE)] }),
        Part(**{ 'name':'TLV3201', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'TLV3201'}), 'ref_prefix':'U', 'fplist':None, 'footprint':'Package_TO_SOT_SMD:SOT-23-5', 'keywords':None, 'description':'', 'datasheet':None, 'pins':[
            Pin(num='1',name='OUT',func=pin_types.PASSIVE),
            Pin(num='2',name='V-',func=pin_types.PASSIVE),
            Pin(num='3',name='IN+',func=pin_types.PASSIVE),
            Pin(num='4',name='IN-',func=pin_types.PASSIVE),
            Pin(num='5',name='V+',func=pin_types.PASSIVE)] }),
        Part(**{ 'name':'AQV258H5A', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'AQV258H5A'}), 'ref_prefix':'U', 'fplist':None, 'footprint':'SparkGap:SMDIP-5_W9.53mm_AQV258', 'keywords':None, 'description':'', 'datasheet':None, 'pins':[
            Pin(num='1',name='LED_A',func=pin_types.PASSIVE),
            Pin(num='2',name='LED_K',func=pin_types.PASSIVE),
            Pin(num='3',name='NC3',func=pin_types.PASSIVE),
            Pin(num='4',name='OUT1',func=pin_types.PASSIVE),
            Pin(num='6',name='OUT2',func=pin_types.PASSIVE)] }),
        Part(**{ 'name':'NTC_10k', 'dest':TEMPLATE, 'tool':SKIDL, 'aliases':Alias({'NTC_10k'}), 'ref_prefix':'RT', 'fplist':None, 'footprint':'Resistor_SMD:R_0603_1608Metric', 'keywords':None, 'description':'', 'datasheet':None, 'pins':[
            Pin(num='1',name='1',func=pin_types.PASSIVE),
            Pin(num='2',name='2',func=pin_types.PASSIVE)] })])