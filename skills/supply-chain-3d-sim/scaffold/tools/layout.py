#!/usr/bin/env python3
"""The client's board: columns in flow order, site templates stacked in each column.

EXAMPLE CLIENT (fictional): Example Co., a drinks maker (cans, bottles, juice boxes) with two own plants, one
co-packer, two 3PL warehouses and five customer channels. Replace everything below with the
client's network; keep ids in sync with web/src/scenario.js (node ids, pile ids, line ids).

Run: python3 tools/layout.py  ->  build/layout.json + build/layout_top.svg
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from layout_lib import Board, Depot, Plant, Warehouse, Endpoint

OUT = os.path.join(os.path.dirname(__file__), '..', 'build')

LABEL = {
    'syrup_citrus': 'Citrus syrup', 'syrup_cola': 'Cola syrup', 'tea_base': 'Tea concentrate',
    'juice_base': 'Juice concentrate', 'flavor': 'Flavor concentrate', 'can12': '12 oz cans', 'bottle16': '16 oz bottles',
    'lid': 'Can lids', 'cap': 'Bottle caps', 'label': 'Bottle labels', 'carton': 'Carton stock', 'tray': 'Shipping trays',
}

def mats(prefix, ids):
    return [('%s_%s' % (prefix, m.upper()), m, LABEL[m]) for m in ids]

def fg(prefix, dests):
    out = []
    for dest, n, name in dests:
        for i in range(n):
            out.append(('%s_FG_%s%d' % (prefix, dest.upper(), i + 1), dest, 'Finished goods to ' + name))
    return out

b = Board(seed=7)

# 1 PROCURE: compact depots (several suppliers may share one; each truck keeps its own supplier + PO)
c1 = b.column('1', 'PROCURE', spread=True)
c1.add(Depot('dep_cont', 'Can + bottle maker', 'cans, PET bottles', ['containers'], load='load_bottles'))
c1.add(Depot('dep_ingr', 'Ingredients supplier', 'syrups, concentrates', ['ingredients'], load='load_totes'))
c1.add(Depot('dep_pack', 'Lids + packaging', 'lids, caps, labels, cartons', ['packaging'], load='load_closures'))
c1.add(Depot('dep_corr', 'Corrugate supplier', 'shipping trays', ['corrugate'], load='load_corrugate'))

# 3 MAKE (2 PLAN is information: it lives in the planning-files panel, not on the board)
c3 = b.column('3', 'MAKE')
c3.add(Plant('plant_a', 'Plant A', short='Plant A', owner='client', steps=('2.1', '3.1'), docks_in=4, docks_out=3,
             lines=[('A1', 'fill_can', 'Line 1 · citrus cans'), ('A2', 'fill_can', 'Line 2 · citrus + cola cans'),
                    ('A3', 'fill_bottle', 'Line 3 · iced tea 16 oz'), ('A4', 'fill_bottle', 'Line 4 · iced tea 16 oz')],
             materials=mats('PA', ['syrup_citrus', 'syrup_cola', 'tea_base', 'flavor', 'label',
                                   'can12', 'bottle16', 'lid', 'cap', 'tray']),
             fg=fg('PA', [('dc_east', 2, 'DC East'), ('dc_west', 2, 'DC West')])))
c3.add(Plant('plant_b', 'Plant B', short='Plant B', owner='client', steps=('2.2', '3.2'), docks_in=3, docks_out=3,
             lines=[('B1', 'fill_can', 'Line 1 · citrus cans'), ('B2', 'fill_bottle', 'Line 2 · iced tea 16 oz'),
                    ('B3', 'fill_can', 'Line 3 · cola cans')],
             materials=mats('PB', ['syrup_citrus', 'syrup_cola', 'tea_base', 'flavor', 'label',
                                   'can12', 'bottle16', 'lid', 'cap', 'tray']),
             fg=fg('PB', [('dc_east', 1, 'DC East'), ('dc_west', 2, 'DC West')])))
c3.add(Plant('copack', 'Co-packer', short='Co-packer', kind='comanufacturer', owner='partner', steps=('2.3', '3.3'),
             docks_in=2, docks_out=2, tanks=1, parking_rows=1,
             lines=[('P1', 'fill_pouch', 'Line 1 · juice boxes'), ('P2', 'fill_pouch', 'Line 2 · juice boxes')],
             materials=mats('CP', ['juice_base', 'carton', 'tray']),
             fg=fg('CP', [('dc_east', 1, 'DC East'), ('dc_west', 1, 'DC West')])))

# 4 DISTRIBUTE
c4 = b.column('4', 'DISTRIBUTE')
c4.add(Warehouse('dc_east', 'DC East (3PL)', '4.1', short='DC East'))
c4.add(Warehouse('dc_west', 'DC West (3PL)', '4.2', short='DC West'))

# 5 SELL: compact end points
c5 = b.column('5', 'SELL', spread=True)
c5.add(Endpoint('mass', 'Mass retailer', 'national chain DCs'))
c5.add(Endpoint('grocery', 'Grocery chain', 'regional DCs'))
c5.add(Endpoint('club', 'Club store', 'pallet programs'))
c5.add(Endpoint('ecom', 'E-commerce', 'marketplace fulfilment'))
c5.add(Endpoint('distrib', 'Distributor', 'convenience stores'))

b.build(OUT)
