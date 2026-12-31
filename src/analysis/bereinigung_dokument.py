"""Schreibt die bereinigte Excel-Datei mit Dokumentationsblatt.

Die Texte des Dokumentationsblatts beschreiben die Bereinigung vom 28.11.2026.
Die darin genannten Prüfergebnisse rechnet `bereinigen.py` vor dem Schreiben
nach und bricht ab, wenn sie nicht mehr zutreffen. Das Erstellungsdatum ist
fester Text; die Prüfsummen stammen von den tatsächlich verwendeten Dateien.
"""
import hashlib
import math

import xlsxwriter
from xlsxwriter.utility import xl_col_to_name as COL

import quellen_bka
from pfade import PKS_DATEIEN, RAW
from quellen_destatis import AZR_URL

T62_URL = quellen_bka.BASIS + quellen_bka.T62 + quellen_bka.ENDE
T61_URL = (quellen_bka.BASIS + "2025/Bund/Tatverdaechtige/BU-TV-23-T61-TV-nichtdeutsch-Aufenthaltsanlass_xls"
           + quellen_bka.ENDE)


def schreibe(ziel, e):
    """e: Ergebnis von bereinigen.rechne()"""
    ORIG, LIMIT, YEARS, D, NEW = PKS_DATEIEN["original"], e.schwelle, e.jahre, e.delikte, e.neue
    data, stats, changes, new, masked = e.daten, e.statistik, e.geaendert, e.neu, e.maskiert
    sens, stich, nonres = e.empfindlichkeit, e.stichtag, e.nicht_ansaessig
    wb=xlsxwriter.Workbook(ziel)
    F=lambda **k:wb.add_format({'font_name':'Calibri','font_size':11,'valign':'top',**k})
    base=F(); h1=F(bold=True,font_size=16); h2=F(bold=True,font_size=13,bottom=1)
    th=F(bold=True,bg_color='#DDEBF7',border=1,text_wrap=True); td=F(border=1,text_wrap=True)
    tdi=F(border=1,num_format='#,##0'); tdf=F(border=1,num_format='#,##0.00'); tdp=F(border=1,num_format='+0.0%;-0.0%;0%')
    para=F(text_wrap=True); inp=F(border=2,bg_color='#FFF2CC',bold=True,align='left')
    fi=F(num_format='#,##0'); fr=F(num_format='#,##0.00'); fp=F(num_format='+0%;-0%;0%')
    doc=wb.add_worksheet('Dokumentation')
    sheets={y:wb.add_worksheet(str(y)) for y in YEARS}
    doc.set_column(0,0,32); doc.set_column(1,1,34); doc.set_column(2,7,19)
    row=0
    def title(t,f=h2):
        nonlocal row
        if f is h2: row+=1
        doc.merge_range(row,0,row,7,t,f); doc.set_row(row,22 if f is h1 else 19); row+=1
    def text(t):
        nonlocal row
        doc.merge_range(row,0,row,7,t,para); doc.set_row(row,15.5*max(1,math.ceil(len(t)/165))); row+=1
    def table(head,rows,fm=None):
        nonlocal row
        widths=[32,34]+[19]*6
        wide=len(head)==2
        if wide: widths=[32,34+19*6]
        def height(vals): return 15.5*max(max(1,math.ceil(len(str(v))/(widths[i]*1.05))) for i,v in enumerate(vals))
        def put(i,v,f):
            if wide and i==1: doc.merge_range(row,1,row,7,v,f)
            else: doc.write(row,i,v,f)
        for i,v in enumerate(head): put(i,v,th)
        doc.set_row(row,height(head)); row+=1
        for r in rows:
            for i,v in enumerate(r):
                put(i,v,(fm[i] if fm and fm[i] else (tdi if isinstance(v,int) and i>0 else tdf if isinstance(v,float) else td)))
            doc.set_row(row,height(r)); row+=1

    title('PKS 2023–2025: bereinigte Tabelle – Dokumentation',h1)
    text('Erstellt am 28.11.2026 mit Claude Code (KI-Assistent) aus PKS_2025_2024_2023.xlsx und amtlichen Quellen (BKA, Destatis). Die Originaldatei wurde nicht verändert.')
    title('Einstellung')
    doc.write(row,0,'Schwelle „kleine Fallzahl“',th); doc.write(row,1,LIMIT,inp); wb.define_name('Schwelle',f"=Dokumentation!$B${row+1}"); row+=1
    text('Zeilen mit weniger Tatverdächtigen als dieser Wert werden in den Jahresblättern in der Spalte „unter Schwelle“ mit „ja“ markiert und grau-kursiv dargestellt. Der Wert 20 ist eine Setzung, kein amtlicher Standard, und kann hier geändert werden.')

    title('1. Aufbau der Jahresblätter')
    table(['Spalte','Bedeutung'],[
     ['Land','Staatsangehörigkeit. „Ausländer“ = alle nichtdeutschen Tatverdächtigen (Summenzeile, enthält auch nicht gelistete Staaten). „Deutschland“ = deutsche Tatverdächtige.'],
     ['Bevölkerung','Personen am 31.12. des Berichtsjahres (Ausländer: Ausländerzentralregister; Deutsche: Bevölkerungsfortschreibung, Zensus 2022).'],
     ['… – Tatverdächtige','Absolute Zahl aus BKA-Tabelle T62 (neu hinzugefügt).'],
     ['… – Rate','Formel: Tatverdächtige / Bevölkerung × 100.000. Ungerundet gespeichert, mit 2 Nachkommastellen angezeigt.'],
     ['… – Abweichung ggü. Deutschland','Formel: Rate / Rate Deutschland − 1. Als Prozent formatiert; gespeichert ist der Faktor (1,95 = +195 % = 2,95-fach). −100 % bedeutet 0 Tatverdächtige.'],
     ['… – unter Schwelle','„ja“, wenn Tatverdächtige < Schwelle (siehe oben).'],
     ['Anmerkung','Neu ergänzt, korrigiert oder eingeschränkt vergleichbar.']])
    text('Länderauswahl: alle Staatsangehörigkeiten mit mindestens 10.000 Personen im Ausländerzentralregister am 31.12. des jeweiligen Jahres (ohne „Staatenlos“ und „Ungeklärt“, die keine Staaten sind). Die Regel wurde aus der Originaldatei abgeleitet; sie ist dort nicht dokumentiert. Sortierung: Körperverletzungsrate absteigend.')
    def deltab(vals,f):
        nonlocal row
        doc.write(row,0,vals[0],f); doc.write(row,1,vals[1],f); doc.merge_range(row,2,row,7,vals[2],f)
        doc.set_row(row,31 if len(vals[2])>110 else 16); row+=1
    deltab(['Spaltenname','Straftatenschlüssel BKA','Genaue amtliche Bezeichnung (T62, 2025)'],th)
    for d,k in D: deltab([d,k,e.bezeichnung[k].strip()],td)

    title('2. Vorgehen')
    table(['Schritt','Was gemacht wurde'],[
     ['1. Interne Prüfung','Struktur, Dubletten, fehlende Werte, Ganzzahligkeit der aus Rate × Bevölkerung abgeleiteten Fallzahlen, Formel der Abweichungsspalten, gefährliche KV ≤ KV.'],
     ['2. Abgleich Tatverdächtige','BKA-Tabelle T62 (2023–2025) heruntergeladen. Alle 1.300 Raten der Originaldatei (260 Zeilen × 5 Delikte) stimmen auf 2 Nachkommastellen mit T62 ÷ Bevölkerung überein; alle ausgewiesenen Abweichungswerte sind korrekt.'],
     ['3. Abgleich Bevölkerung','Destatis-Berichte „Ausländische Bevölkerung“ 2023–2025 (Tabelle csv-12521-10) und Bevölkerungsfortschreibung. 251 von 257 Ausländerzeilen (inkl. Summenzeile) exakt; abweichend nur Serbien und Schweiz in allen Jahren.'],
     ['4. Prüfung „n < 5“','Die Originaldatei setzte „n < 5“ nur, wenn 1–4 Tatverdächtige vorlagen UND die Rate über der deutschen lag (75 Fälle). Lag sie darunter, stand der Zahlenwert da (69 Fälle).'],
     ['5. Vollständigkeit','Sechs Staaten mit ≥ 10.000 Personen fehlten in allen Jahren.'],
     ['6. Bereinigung','Neue Datei erzeugt (Änderungen siehe Abschnitt 3).'],
     ['7. Kontrolle der neuen Datei','Skriptprüfungen: Länderauswahl entspricht in jedem Jahr genau der 10.000er-Regel; Raten weichen vom Original nur bei geänderter Bevölkerung ab; Formeln mit LibreOffice neu berechnet und mit den unabhängig in Python gerechneten Werten verglichen.']])
    text('Hinweis zur Originaldatei: Sie wurde während der Prüfung (28.11.2026, 00:07 Uhr) offenbar mit LibreOffice neu gespeichert (Dateigröße geändert, Sperrdatei vorhanden). Der zellgenaue Abgleich mit BKA und Destatis (Schritte 2–4) lief auf dem neu gespeicherten Stand.')

    title('3. Änderungen gegenüber der Originaldatei')
    table(['Änderung','Details und Begründung'],[
     ['Sechs Staaten ergänzt','Russische Föderation, Moldau, Montenegro, Belarus, Venezuela, Sudan (18 neue Zeilen). Warum sie fehlten, ist ungeklärt. Namensabweichungen zwischen BKA und Destatis gibt es nur bei Belarus und Sudan.'],
     ['Serbien: Bevölkerung','Auf den von Destatis ausgewiesenen AZR-Wert gesetzt (Schlüssel 133+170). Vermutung: Das Original enthält nur Schlüssel 170; nicht belegt. T62 führt nur 170. Wer nur 170 vergleichen will, kann den Originalwert aus der Tabelle unten verwenden.'],
     ['Schweiz: Bevölkerung','Auf AZR-Wert gesetzt. Herkunft der Originalwerte unklar (in den AZR-Berichten nicht gefunden).'],
     ['Deutschland 2023: Bevölkerung','71.761.258 (Basis Zensus 2011) ersetzt durch 71.347.057 (Basis Zensus 2022), passend zu 2024 und 2025. Dadurch ändern sich alle Abweichungswerte 2023 geringfügig.'],
     ['Fallzahlen ergänzt','Spalten „Tatverdächtige“ aus T62.'],
     ['„n < 5“ ersetzt','Alle 75 Einträge durch berechnete Zahlenwerte ersetzt (die Fallzahlen sind in T62 öffentlich). Stattdessen einheitliche Markierung unabhängig von der Richtung der Abweichung.'],
     ['Formeln','Raten, Abweichungen und Markierungen sind Excel-Formeln.'],
     ['Stichtag','Bewusst unverändert: 31.12. des Berichtsjahres.']])
    table(['Jahr','Raten unverändert','Raten geändert','Abw. unverändert','Abw. geändert','„n < 5“ ersetzt'],
          [[str(y),stats[y]['rs'],stats[y]['rc'],stats[y]['ds'],stats[y]['dc'],sum(m[0]==y for m in masked)] for y in YEARS])
    title('3a. Geänderte Raten (alle Fälle)')
    table(['Land','Delikt','Jahr','Bevölkerung alt','Bevölkerung neu','Rate alt','Rate neu'],[[c[1],c[2],str(c[0]),c[3],c[4],c[5],c[6]] for c in changes])
    title('3b. Neu ergänzte Zeilen (Raten je 100.000)')
    table(['Land','Jahr','Bevölkerung']+[d for d,_ in D],[[n[1],str(n[0]),n[2]]+n[3:] for n in new])
    title('3c. Ersetzte „n < 5“-Einträge')
    table(['Land','Delikt','Jahr','Tatverdächtige','Rate','Abweichung'],[[m[1],m[2],str(m[0]),m[3],m[4],m[5]] for m in masked],[None]*5+[tdp])

    title('4. Grenzen der Aussagekraft (nicht bereinigt)')
    table(['Thema','Erläuterung'],[
     ['Tatverdächtige ≠ Täter','Die PKS zählt polizeilich Verdächtige, keine Verurteilten. Anzeigeverhalten und Kontrolldichte wirken mit.'],
     ['Alter und Geschlecht','Nicht standardisiert. Durchschnittsalter 2025 (AZR): Ausländer 38,2 Jahre, Syrien 27,3, Afghanistan 26,9, Japan 40,6. Ein Teil der Unterschiede dürfte auf die Struktur zurückgehen.'],
     ['Gemischte Bevölkerungsquellen','Ausländer aus dem AZR, Deutsche aus der Fortschreibung. Siehe 4a.'],
     ['Nicht Ansässige','Zähler enthält Personen, die meist nicht im Nenner stehen (Durchreisende, unerlaubter Aufenthalt). Siehe 4c.'],
     ['Stichtag','Das BKA teilt durch die Bevölkerung am 31.12. des Vorjahres. Die Raten hier sind keine amtlichen Tatverdächtigenbelastungszahlen; diese lassen zudem Kinder unter 8 Jahren weg, hier sind alle Altersgruppen enthalten. Siehe 4b.'],
     ['Doppelte Staatsangehörigkeit','Personen mit deutscher und weiterer Staatsangehörigkeit zählen als deutsch.'],
     ['Delikte nicht addieren','Gefährliche KV ist in KV enthalten. Eine Person kann in mehreren Delikten gezählt sein.'],
     ['Delikt-Umfang','„Sexualdelikte“ ohne Kindesmissbrauch und Pornografie. „Straftaten gegen das Leben“ enthält auch fahrlässige Tötung.'],
     ['Kleine Gruppen','Raten kleiner Gruppen und seltener Delikte schwanken stark.'],
     ['Sudan und Serbien','Bevölkerung enthält je einen alten Staatsangehörigkeitsschlüssel, der in T62 keine eigene Spalte hat. Südsudan (Schlüssel 278) ist beim Sudan nicht enthalten.']])
    title('4a. Verhältnis der Raten Ausländer zu Deutschen 2025 – Einfluss der Bevölkerungsquelle')
    table(['Delikt','diese Tabelle (AZR 14.070.225)',f'mit Fortschreibung (12.430.895)'],sens)
    title('4b. Stichtag: um wie viel die Rate mit Vorjahresbevölkerung (BKA-Konvention, AZR) abweichen würde')
    text('Prozentwert = Änderung der Rate, wenn statt des 31.12. des Berichtsjahres der 31.12. des Vorjahres verwendet wird.')
    table(['Jahr','Ausländer gesamt','Land mit stärkster Senkung','Änderung','Land mit stärkster Erhöhung','Änderung'],[[str(s[0])]+s[1:] for s in stich],[None,tdp,None,tdp,None,tdp])
    title('4c. Nichtdeutsche Tatverdächtige 2025 ohne Aufenthalt in Deutschland bzw. mit unerlaubtem Aufenthalt (T61)')
    table(['Delikt','Nichtdeutsche TV','kein Aufenthalt in DE','unerlaubter Aufenthalt','Anteil zusammen'],nonres,[None,None,None,None,F(border=1,num_format='0.0%')])
    text('Das ist eine Untergrenze: Auch unter „erlaubtem Aufenthalt“ können Personen sein, die nicht in der Bevölkerungszahl stehen (z. B. Touristen).')

    title('5. Quellen (abgerufen am 28.11.2026)')
    P='https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Bevoelkerungsstand/Tabellen/zensus-geschlecht-staatsangehoerigkeit-'
    src=[(f'BKA T62 PKS {y}',T62_URL.format(jahr=y),f'bka_t62_{y}.xlsx') for y in YEARS]
    src+=[('BKA T61 PKS 2025',T61_URL,'bka_t61_2025.xlsx')]
    src+=[(f'Destatis Ausländische Bevölkerung {y}',AZR_URL.format(jj=str(y)[2:]),f'destatis_azr_{y}.xlsx') for y in YEARS]
    src+=[('Destatis Deutsche 31.12.2023 (Zensus 2022)',P+'2023-basis-2022.html',None),('Destatis Deutsche 31.12.2023 (Zensus 2011, Originalwert)',P+'2023.html',None),
          ('Destatis Deutsche 31.12.2024','https://www.destatis.de/EN/Themes/Society-Environment/Population/Current-Population/Tables/census-sex-and-citizenship-2024-basis-2022.html',None),
          ('Destatis Deutsche 31.12.2025',P+'2025.html',None)]
    sha=lambda p:hashlib.sha256(open(p,'rb').read()).hexdigest()
    for n,u,f in src:
        doc.write(row,0,n,td); doc.merge_range(row,1,row,7,u,td); doc.set_row(row,31); row+=1
        if f: doc.write(row,0,'   SHA-256 der Datei',td); doc.merge_range(row,1,row,7,sha(RAW/f),td); row+=1
    doc.write(row,0,'Originaldatei (Stand der Verarbeitung)',td); doc.merge_range(row,1,row,7,'SHA-256 '+sha(ORIG),td); doc.set_row(row,31); row+=1
    doc.set_landscape(); doc.fit_to_pages(1,0); doc.set_paper(9)

    head=['Land','Bevölkerung']
    for d,_ in D: head+=[f'{d} – Tatverdächtige',f'{d} – Rate',f'{d} – Abweichung ggü. Deutschland',f'{d} – unter Schwelle']
    head+=['Anmerkung']
    hf=F(bold=True,bg_color='#DDEBF7',border=1,text_wrap=True)
    grey=wb.add_format({'font_color':'#808080','italic':True})
    for y,ws in sheets.items():
        rows=data[y]; n=len(rows)
        ws.write_row(0,0,head,hf); ws.set_row(0,48); ws.freeze_panes(1,1)
        ws.set_column(0,0,30); ws.set_column(1,1,13); ws.set_column(2,len(head)-2,15); ws.set_column(len(head)-1,len(head)-1,70)
        for i,r in enumerate(rows,1):
            e=i+1
            ws.write(i,0,r['land']); ws.write(i,1,r['pop'],fi)
            for j,_ in enumerate(D):
                c=2+4*j; tvc,rc=COL(c),COL(c+1)
                ws.write(i,c,r['tv'][j],fi)
                ws.write_formula(i,c+1,f'={tvc}{e}/$B{e}*100000',fr,r['rate'][j])
                ws.write_formula(i,c+2,f'={rc}{e}/INDEX({rc}$2:{rc}${n+1},MATCH("Deutschland",$A$2:$A${n+1},0))-1',fp,r['dev'][j])
                ws.write_formula(i,c+3,f'=IF({tvc}{e}<Schwelle,"ja","")',None,'ja' if r['tv'][j]<LIMIT else '')
            ws.write(i,len(head)-1,r['note'])
        for j,_ in enumerate(D):
            c=2+4*j
            ws.conditional_format(1,c,n,c+3,{'type':'formula','criteria':f'=${COL(c)}2<Schwelle','format':grey})
        ws.autofilter(0,0,n,len(head)-1)
    wb.close()
