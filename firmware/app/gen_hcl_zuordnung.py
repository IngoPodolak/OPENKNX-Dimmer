#!/usr/bin/env python3
"""Erzeugt DimmerHcl.share.xml: Seite "HCL-Zuordnung" für den Dimmer.

Jeder Tunable-White-Kanal (TW 1..8) und RGBTW-Kanal (1..3) bekommt einen Lichtmanager
(OFM-LightManager, Auswahl über dessen ParameterType PT-LMGMasterSelect), die Wirkung
(nur Farbtemperatur oder Farbtemperatur + Helligkeit) und das Verhalten bei manueller Bedienung.
Je Zeile ein KO "HCL aktiv" (DPT 1.003, schreib-/lesbar).
Aufruf:  python3 gen_hcl_zuordnung.py   (im Ordner app/)
"""
from pathlib import Path

ROWS = [(f"TW-Kanal {i}", "TW", i) for i in range(1, 9)] + [(f"RGBTW-Kanal {i}", "RGBTW", i) for i in range(1, 4)]
N = len(ROWS)
# Objektnummern (siehe LedDimmerCV12.xml): Block 50 je Lichtkanal
TW_BASE, RGBTW_BASE, BLOCK, KO_SINGLE = 900, 1800, 50, 900

params, prefs, kos, korefs, grid = [], [], [], [], []
for r, (label, kind, idx) in enumerate(ROWS, start=1):
    pid = lambda n: f"%AID%_UP-%TT%{r:02d}{n:03d}"
    rid = lambda n: f"{pid(n)}_R-%TT%{r:02d}{n:03d}01"
    off = (r - 1) * 2
    params += [
        f'<Parameter Id="{pid(1)}" Name="Row{r}Master" ParameterType="%AID%_PT-LMGMasterSelect" Offset="{off}" BitOffset="0" Text="{label}: Lichtmanager" Value="0" />',
        f'<Parameter Id="{pid(2)}" Name="Row{r}Axes" ParameterType="%AID%_PT-HCZAxes" Offset="{off + 1}" BitOffset="0" Text="{label}: Wirkung" Value="0" />',
        f'<Parameter Id="{pid(3)}" Name="Row{r}Pause" ParameterType="%AID%_PT-HCZPause" Offset="{off + 1}" BitOffset="1" Text="{label}: bei manueller Bedienung" Value="1" />',
    ]
    prefs += [f'<ParameterRef Id="{rid(n)}" RefId="{pid(n)}" />' for n in (1, 2, 3)]
    oid = f"%AID%_O-%TT%00{r:03d}"
    # Objektnummer im Block des Lichtkanals (TW n: 900 + 50 (n-1) + 40, RGBTW n: 1800 + 50 (n-1) + 40), relativ zu KoSingleOffset
    num = (TW_BASE if kind == "TW" else RGBTW_BASE) + (idx - 1) * BLOCK + 40 - KO_SINGLE
    mt = "22" if kind == "TW" else "25"   # ModuleType LED_TW / LED_RGBTW: Kanalname P-<mt><cc>002
    kos.append(
        f'<ComObject Id="{oid}" Name="Row{r}Active" Text="HCL aktiv" Number="{num}" FunctionText="{kind} {idx}" '
        f'ObjectSize="1 Bit" ReadFlag="Enabled" WriteFlag="Enabled" CommunicationFlag="Enabled" TransmitFlag="Enabled" '
        f'UpdateFlag="Disabled" ReadOnInitFlag="Disabled" DatapointType="DPST-1-3" />')
    korefs.append(f'<ComObjectRef Id="{oid}_R-%TT%00{r:03d}01" RefId="{oid}" Text="{kind} {idx}: {{{{0:}}}} HCL aktiv" FunctionText="{kind} {idx}" '
                  f'TextParameterRefId="%AID%_P-{mt}{idx:02d}002_R-{mt}{idx:02d}00201" />')
    grid.append(f'''
                  <ParameterSeparator Id="%AID%_PS-nnn" Text="{label}" Cell="{r + 1},1" />
                  <ParameterRefRef RefId="{rid(1)}" Cell="{r + 1},2" />
                  <choose ParamRefId="{rid(1)}">
                    <when test="!=0">
                      <ParameterRefRef RefId="{rid(2)}" Cell="{r + 1},3" />
                      <ParameterRefRef RefId="{rid(3)}" Cell="{r + 1},4" />
                      <ComObjectRefRef RefId="{oid}_R-%TT%00{r:03d}01" />
                    </when>
                  </choose>''')

rows_xml = "\n".join(f'                    <Row Id="%AID%_PB-nnn_R-{i}" Name="Row{i}" />' for i in range(1, N + 2))
nl = "\n              "
xml = f'''<?xml version="1.0" encoding="utf-8"?>
<KNX xmlns:op="http://github.com/OpenKNX/OpenKNXproducer" xmlns="http://knx.org/xml/project/20">
  <!-- ERZEUGT von gen_hcl_zuordnung.py - nicht von Hand ändern.
       HCL-Zuordnung: verbindet TW-/RGBTW-Kanäle des Dimmers mit den Lichtmanagern aus OFM-LightManager. -->
  <ManufacturerData>
    <Manufacturer RefId="M-00FA">
      <ApplicationPrograms>
        <ApplicationProgram>
          <Static>
            <ParameterTypes>
              <ParameterType Id="%AID%_PT-HCZAxes" Name="HCZAxes">
                <TypeRestriction Base="Value" SizeInBit="1" UIHint="DropDown">
                  <Enumeration Text="nur Farbtemperatur" Value="0" Id="%ENID%" />
                  <Enumeration Text="Farbtemperatur + Helligkeit" Value="1" Id="%ENID%" />
                </TypeRestriction>
              </ParameterType>
              <ParameterType Id="%AID%_PT-HCZPause" Name="HCZPause">
                <TypeRestriction Base="Value" SizeInBit="2" UIHint="DropDown">
                  <Enumeration Text="HCL läuft weiter" Value="0" Id="%ENID%" />
                  <Enumeration Text="HCL pausiert bis Ausschalten" Value="1" Id="%ENID%" />
                  <Enumeration Text="HCL pausiert bis KO &quot;HCL aktiv&quot; = 1" Value="2" Id="%ENID%" />
                </TypeRestriction>
              </ParameterType>
            </ParameterTypes>
            <Parameters>
              <Union SizeInBit="{N * 16}">
                <Memory CodeSegment="%AID%_RS-04-00000" Offset="0" BitOffset="0" />
                {(nl + "  ").join(params)}
              </Union>
            </Parameters>
            <ParameterRefs>
              {nl.join(prefs)}
            </ParameterRefs>
            <ComObjectTable>
              {nl.join(kos)}
            </ComObjectTable>
            <ComObjectRefs>
              {nl.join(korefs)}
            </ComObjectRefs>
          </Static>
          <Dynamic>
            <Channel Name="HclChannel" Text="HCL-Zuordnung" Number="%PREFIX%" Id="%AID%_CH-%PREFIX%" HelpContext="Empty" Icon="table-clock">
              <ParameterBlock Id="%AID%_PB-nnn" Name="HclAssign" Text="Kanäle" Icon="table-clock" ShowInComObjectTree="true">
                <ParameterSeparator Id="%AID%_PS-nnn" Text="Human Centric Lighting" UIHint="Headline" />
                <ParameterSeparator Id="%AID%_PS-nnn" Text="Die Kurven (Uhrzeit-Tabellen, Astro, Außenfühler, Master/Slave) werden unter &quot;Lichtmanager&quot; eingestellt. Hier wird festgelegt, welcher Kanal welchem Lichtmanager folgt. Die Werte eines Lichtmanagers können zusätzlich auf den Bus gesendet werden; so folgen auch andere Geräte (DALI-Gateway, weitere Dimmer) derselben Kurve." UIHint="Information" />
                <ParameterSeparator Id="%AID%_PS-nnn" Text="&quot;Helligkeit&quot; wirkt nur, solange der Kanal eingeschaltet ist; HCL schaltet keinen Kanal ein. Eine manuelle Änderung von Farbtemperatur oder Helligkeit am Kanal gilt als manuelle Bedienung." UIHint="Information" />
                <ParameterBlock Id="%AID%_PB-nnn" Inline="true" Layout="Grid">
                  <Rows>
{rows_xml}
                  </Rows>
                  <Columns>
                    <Column Id="%AID%_PB-nnn_C-1" Name="Col1" Width="20%" />
                    <Column Id="%AID%_PB-nnn_C-2" Name="Col2" Width="24%" />
                    <Column Id="%AID%_PB-nnn_C-3" Name="Col3" Width="26%" />
                    <Column Id="%AID%_PB-nnn_C-4" Name="Col4" Width="30%" />
                  </Columns>
                  <ParameterSeparator Id="%AID%_PS-nnn" Text="Kanal" Cell="1,1" UIHint="Headline" />
                  <ParameterSeparator Id="%AID%_PS-nnn" Text="Lichtmanager" Cell="1,2" UIHint="Headline" />
                  <ParameterSeparator Id="%AID%_PS-nnn" Text="Wirkung" Cell="1,3" UIHint="Headline" />
                  <ParameterSeparator Id="%AID%_PS-nnn" Text="Bei manueller Bedienung" Cell="1,4" UIHint="Headline" />{"".join(grid)}
                </ParameterBlock>
              </ParameterBlock>
            </Channel>
          </Dynamic>
        </ApplicationProgram>
      </ApplicationPrograms>
    </Manufacturer>
  </ManufacturerData>
</KNX>
'''
Path(__file__).with_name("DimmerHcl.share.xml").write_text(xml, encoding="utf-8")
print(f"DimmerHcl.share.xml geschrieben ({N} Zeilen)")
