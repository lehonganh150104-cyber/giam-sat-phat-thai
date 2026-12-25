#!/usr/bin/env python3
"""Tính lại độc lập các ca giả lập bằng công thức gốc rồi so với kết quả web (file JSON do kiem-thu-doc-lap.js ghi).
Nguồn công thức: IPCC 2006 Quyển 2 Ch.2 và Ch.3 (đốt nhiên liệu), Quyển 3 Ch.2 Pt 2.1 (clinker), Ch.4 Bảng 4.1 (thép),
Quyển 1 Ch.3 Pt 3.1 và 3.2 (độ bất định); Quy định (EU) 2023/956 Điều 3(21), Phụ lục I và Phụ lục IV; Nghị định 06/2022/NĐ-CP
sửa đổi bởi Nghị định 119/2025/NĐ-CP, điểm a khoản 8 Điều 19. Chạy: python3 tests/kiem-thu-doc-lap.py ket-qua.json"""
import json, math, sys

d = json.load(open(sys.argv[1], encoding='utf-8'))
GWP = {'AR5': (28, 265), 'AR6': (27.9, 273)}
FUEL = {'bituminous': (25.8, 94600, 1, 1.5), 'fo': (40.4, 77400, 3, 0.6)}   # TJ/kt, kg CO2/TJ, kg CH4/TJ, kg N2O/TJ (Bảng 2.2, nhiệt điện)
CH4_MFG = {'bituminous': 10}   # Bảng 2.3, xi măng và thép
GRID, STEAM_EF = 0.6187, 0.07
rows = []

def chk(case, item, web, exp, tol=1e-6):
    ok = abs(web - exp) <= tol * max(1, abs(exp))
    rows.append({'ca': case, 'muc': item, 'web': web, 'ky_vong': exp, 'dat': ok})

def fuel(k, t, gwp='AR5', mfg=True):
    ncv, c, m, n = FUEL[k]; tj = t / 1000 * ncv
    if mfg: m = CH4_MFG.get(k, m)
    co2, ch4, n2o = tj * c / 1000, tj * m / 1000, tj * n / 1000
    g = GWP[gwp]; return co2, ch4, n2o, co2 + ch4 * g[0] + n2o * g[1]

# Ca A: xi măng, 12 tháng như nhau
cA = d['calc']['A']; src = {s['id']: s for s in cA['src']}
coal = fuel('bituminous', 9000 * 12); fo = fuel('fo', 150 * 12)
clk = 80000 * 12 * 0.52                       # bậc 1, 0,52 đã gồm CKD
el = 9000 * 12 * GRID; st = 10000 * STEAM_EF
ref = 50 * 1924 / 1000                        # R-410A, AR5 = 0,5×677 + 0,5×3170
tj = 20000 * 0.84 / 1000 / 1000 * 43.0        # diesel di động: lít × khối lượng riêng → kt × NCV
mob = tj * 74100 / 1000 + tj * 3.9 / 1000 * 28 + tj * 3.9 / 1000 * 265
chk('A', 'Than bitum, t CO2e', src['bituminous']['e'], coal[3]); chk('A', 'Dầu FO, t CO2e', src['fo']['e'], fo[3])
chk('A', 'Clinker, t CO2', src['clk']['e'], clk); chk('A', 'Điện mua, t CO2', src['elec']['e'], el)
chk('A', 'Hơi mua, t CO2', src['steam']['e'], st); chk('A', 'R-410A, t CO2e', src['ref0']['e'], ref)
chk('A', 'Diesel di động, t CO2e', src['mob_diesel']['e'], mob)
S1 = coal[3] + fo[3] + clk + ref + mob; S2 = el + st
chk('A', 'Phạm vi 1, t CO2e', cA['s1'], S1); chk('A', 'Phạm vi 2, t CO2e', cA['s2'], S2)
chk('A', 'Phạm vi 1 qua giao diện', d['uiInv']['s1'], S1)
# độ bất định: U = căn(Uad² + Uef²) mỗi nguồn; tổng = căn(Σ(U·E)²)/ΣE
U = {'bituminous': math.hypot(2, 7), 'fo': math.hypot(2, 2), 'clk': math.hypot(3, 10), 'ref0': 10, 'mob_diesel': math.hypot(5, 5)}
E1 = {'bituminous': coal[3], 'fo': fo[3], 'clk': clk, 'ref0': ref, 'mob_diesel': mob}
u1 = math.sqrt(sum((U[k] / 100 * E1[k]) ** 2 for k in U)) / S1
chk('A', 'Độ bất định phạm vi 1 (tỷ lệ)', cA['u1'], u1)
# CBAM: chỉ CO2, hơi mua vào phần trực tiếp, điện là gián tiếp (xi măng)
dirE = coal[0] + fo[0] + clk + st; prod = 100000 * 12
chk('A', 'CBAM trực tiếp, t CO2', cA['split']['dir'], dirE); chk('A', 'CBAM gián tiếp, t CO2', cA['split']['ind'], el)
see = dirE / prod + 9000 * 12 / prod * GRID
P = {2026: 2.5, 2027: 5, 2028: 10, 2029: 22.5, 2030: 48.5, 2031: 61, 2032: 73.5, 2033: 86, 2034: 100}
for r in d['cbamApprox']['last']:
    chk('A', f'Chứng chỉ {r["y"]}, gần đúng', r['cA'], 10000 * see * P[r['y']] / 100)
for r in d['cbamBm']['last']:
    chk('A', f'Chứng chỉ {r["y"]}, mức chuẩn giả định 0,666', r['cA'], 10000 * max(0, see - 0.666 * (100 - P[r['y']]) / 100))
see2 = dirE / prod + 9000 * 12 / prod * 0.70
r = d['cbamEf']['last'][0]; chk('A', 'Chứng chỉ 2026, hệ số điện CBAM 0,70', r['cA'], 10000 * max(0, see2 - 0.666 * 0.975), 1e-6)
chk('A', 'Tiền chứng chỉ 2026, EUR', d['cbamApprox']['last'][0]['eA'], d['cbamApprox']['last'][0]['cA'] * 82.32)
# AR6: CH4 27,9 (đốt nhiên liệu, theo GHGMI) và N2O 273
chk('A', 'Than bitum theo AR6, t CO2e', {s['id']: s for s in d['calc']['A_AR6']['src']}['bituminous']['e'], fuel('bituminous', 108000, 'AR6')[3])

# Ca B: thép lò cao lò thổi
cB = d['calc']['B']; sb = {s['id']: s for s in cB['src']}
chk('B', 'Luyện thép BOF, t CO2', sb['bof']['e'], 200000 * 12 * 1.46)
chk('B', 'Than, t CO2e', sb['bituminous']['e'], fuel('bituminous', 30000 * 12)[3])
chk('B', 'Phạm vi 2, t CO2', cB['s2'], 30000 * 12 * GRID)
chk('B', 'CBAM gián tiếp của thép (không tính)', cB['split']['ind'], 0)

# Ca C: nhiệt điện than, có hai tháng lỗi cố ý
cC = d['calc']['C']; hr0 = 150000 / 1000 * 25.8 * 1e6 / 300000
chk('C', 'Suất hao nhiệt tháng 1, kJ/kWh', cC['hr'][0], hr0)
qC = 150000 * 10 + round(150000 * 1.45) + 150
chk('C', 'Than nhiệt điện (CH4 theo Bảng 2.2), t CO2e', {s['id']: s for s in cC['src']}['bituminous']['e'], fuel('bituminous', qC, mfg=False)[3])
fl = cC['flags']
chk('C', 'Cờ nghi sai đơn vị ở tháng 9', float(['bad', 8] in fl), 1.0)
chk('C', 'Cờ bất thường cường độ ở tháng 4', float(['warn', 3] in fl), 1.0)

# Ca E: hạn ngạch THERMAL-04 năm 2025 = 11.097.421 t, giá 136.000 đ/t
A = 11097421; num = lambda s: float(s.replace('.', '').replace(',', '.'))
for key, E, O in (('quota1', 12e6, 0), ('quota2', 12e6, 5e5), ('quota3', 15e6, 3.5e6)):
    Ou = min(O, 0.3 * A); need = max(0, E - A - Ou)
    chk('E', f'{key}: phần thiếu, t', num(d[key]['kp'][0]), round(need), 1e-9)
    chk('E', f'{key}: chi mua bù, tỷ đ', num(d[key]['kp'][2]), round(need * 136000 / 1e9, 2), 1e-9)
chk('E', 'Cảnh báo vượt 30% hạn ngạch', float(d['quota3']['warn']), 1.0)

# Ca F: quy đổi 1.000 t than bitum
cv = dict(d['conv']); chk('F', 'CO2e AR5 của 1.000 t than bitum (hệ số nhiệt điện), t', num(cv['CO2e (AR5)'].split()[0]), round(fuel('bituminous', 1000, mfg=False)[3], 1), 1e-9)

# Ca G: chỉ số ζ = ln(kiểm kê/ước tính) / căn(σ_ước tính² + σ_doanh nghiệp²), σ = ln(1+U/100)/1,96
g = d['check']; s1 = math.log(1 + g['u'] / 100) / 1.96; s2 = math.log(1 + g['zRep'] / 100) / 1.96
chk('G', 'Chỉ số ζ', g['z'], math.log(g['inv'] / g['sat']) / math.hypot(s1, s2))

ok = sum(r['dat'] for r in rows)
for r in rows:
    print(('ĐẠT ' if r['dat'] else 'LỆCH'), r['ca'], r['muc'], round(r['web'], 6), round(r['ky_vong'], 6))
print(f'{ok}/{len(rows)} phép so khớp')
if len(sys.argv) > 2:
    json.dump(rows, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
sys.exit(0 if ok == len(rows) else 1)
