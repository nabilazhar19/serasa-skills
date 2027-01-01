import math
import tipe_qty
"""Offline checks for quantity provenance; no credentials or Sheet writes."""
import copy
import unittest
from build_rab import Ahs, Builder, DS, EST_BG, PEND_BG, build_audit, plan_patch, rab_requests

import warna_rab
from build_rab import band_requests

class WarnaTests(unittest.TestCase):
    def setUp(self):
        ahs = Ahs([{'u': 'Plester', 's': 'm2', 'h': 1, 'c': 'P'}])
        rows = [{'type': 'sub', 'title': 'PLESTER'}, {'type': 'ahs', 'spec': 'Plester', 'vol': 1, 'estimated': True},
                {'type': 'pending', 'uraian': 'X', 'reason': 'Y'}, {'type': 'ahs', 'spec': 'Plester', 'vol': 2}]
        self.b = Builder({'project': {'tab': 'RAB'}, 'bab': [{'no': 'I', 'title': 'A', 'rows': rows}, {'no': 'II', 'title': 'B', 'rows': rows}]}, ahs).build()

    def test_penanda_di_atas_warna_bab(self):
        reqs = rab_requests(1, self.b, [], 'Audit', {})
        self.assertFalse(any('addBanding' in r for r in reqs))   # banding selalu dikirim lebih dulu, terpisah
        rows = next(r['updateCells']['rows'] for r in reqs if r.get('updateCells', {}).get('range', {}).get('startRowIndex') == DS-1)
        ibab = -1
        for r, c in zip(self.b.rows, rows):
            ibab += r['k'] == 'bab'
            bg = [v['userEnteredFormat'].get('backgroundColor') for v in c['values']]
            if r['k'] == 'bab': self.assertEqual(bg, [warna_rab.rgb(warna_rab.bab(ibab)[0])]*11)
            if r['k'] == 'sub': self.assertEqual(bg, [warna_rab.rgb(warna_rab.bab(ibab)[1])]*11)
            if r['k'] == 'pending': self.assertEqual(bg, [PEND_BG]*11)
            if r.get('estimated'): self.assertEqual((bg[7], bg[6]), (EST_BG, None))

    def test_banding_per_bab_dan_template_dibuang(self):
        lama = [{'bandedRangeId': 7, 'range': {'startRowIndex': 11}}, {'bandedRangeId': 8, 'range': {'startRowIndex': 2}}]
        q = band_requests(1, self.b, lama)
        self.assertEqual(q[0], {'deleteBanding': {'bandedRangeId': 7}})
        rg = [x['addBanding']['bandedRange']['range'] for x in q[1:]]
        self.assertEqual([(r['startRowIndex']+1, r['endRowIndex']) for r in rg], [(a, e) for a, (_, e) in zip(self.b.bab_rows, self.b.subtotals)])

    def test_palet_beda_dan_terbaca(self):
        def L(h):
            f = lambda c: c/12.92 if c <= .03928 else ((c+.055)/1.055)**2.4
            c = warna_rab.rgb(h); return .2126*f(c['red'])+.7152*f(c['green'])+.0722*f(c['blue'])
        for k in (0, 1): self.assertEqual(len({p[k] for p in warna_rab.PALET}), 11)
        for h in [p[0] for p in warna_rab.PALET] + [warna_rab.NAVY, warna_rab.TEAL]: self.assertGreaterEqual(1.05/(L(h)+.05), 4.5)


class QuantityProvenanceTests(unittest.TestCase):
    def setUp(self):
        self.spec = {
            'project': {'title': 'Offline', 'tab': 'RAB'},
            'walls': [], 'openings': [],
            'audit': [{'code': 'OPK', 'name': 'Perapihan bukaan', 'sat': 'm1', 'components': []},
                      {'code': 'P1', 'group': 'kusen', 'name': 'Pintu', 'sat': 'unit', 'components': []}],
            'wall_specs': {'plester': 'Plester', 'aci': {'putih': 'Acian'},
                           'finish': {'interior': {'putih': 'Cat'}}},
            'bab': [{'no': 'IV', 'title': 'Dinding', 'rows': []}],
        }
        self.ahs = Ahs([{'u': u, 's': 'm2', 'h': 1, 'c': u} for u in ['Plester', 'Acian', 'Cat']])

    def render(self, spec):
        b = Builder(spec, self.ahs).build()
        self.assertFalse(b.errors)
        audit, prices = build_audit(spec, b, 'RAB')
        reqs = rab_requests(1, b, [], 'Audit', prices)
        cells = next(r['updateCells']['rows'] for r in reqs if r.get('updateCells', {}).get('range', {}).get('startRowIndex') == DS-1)
        return b, audit, cells

    def test_layer_areas_and_estimates_propagate_without_changing_numbers(self):
        self.spec['walls'] = [{'room': 'WC', 'lantai': 'Lantai 1', 'parts': {'putih': 12.4},
            'layer_parts': {'aci': {'putih': 1.0}, 'finish': {}},
            'estimated': True, 'quantity_note': 'Ukuran WC dari denah.'}]
        self.spec['bab'][0]['rows'] = [{'type': 'wall_plaster'}, {'type': 'wall_aci'}, {'type': 'wall_finish'}]
        b, audit, cells = self.render(self.spec)
        data = [(r,c) for r,c in zip(b.rows,cells) if r['k']=='ahs']
        self.assertEqual([r['c'][7] for r,c in data], [12.4,1.0])
        for r,c in data:
            self.assertEqual(c['values'][7]['userEnteredFormat']['backgroundColor'], EST_BG)
            self.assertNotIn('backgroundColor',c['values'][8]['userEnteredFormat'])
            self.assertIn('formulaValue',c['values'][9]['userEnteredValue'])
            self.assertIn('dataValidation',c['values'][5])
        self.assertEqual(sum('Ukuran WC dari denah.' in r for r in audit),2)

    def test_confirmed_and_pending_are_not_estimates(self):
        rows = self.spec['bab'][0]['rows']
        rows.extend([{'type':'ahs','spec':'Plester','vol':5},
                     {'type':'pending','uraian':'Kolom','reason':'Detail belum tersedia.'}])
        b, audit, cells = self.render(self.spec)
        for r,c in zip(b.rows,cells):
            if r['k']=='ahs': self.assertNotIn('backgroundColor',c['values'][7]['userEnteredFormat'])
            if r['k']=='pending':
                self.assertEqual(r['c'][7:10],['','',''])
                self.assertTrue(all(v['userEnteredFormat']['backgroundColor']==PEND_BG for v in c['values']))

    def test_opening_count_affects_perimeter_and_estimated_aggregate(self):
        self.spec['openings']=[{'code':'P1','jenis':'Pintu','ruang':'Teras > Toko 1',
            'lantai':'Lantai 1','w':.8,'h':2.3,'vol':2,'spec':'Pintu 80 x 230 cm','estimated':True}]
        self.spec['bab'][0]['rows']=[{'type':'openingan'}, {'type':'openings'}]
        b, audit, cells = self.render(self.spec)
        items=[r for r in b.rows if r['k'] in ('audit','kusen')]
        self.assertEqual([r['c'][7] for r in items],[10.8,2])
        self.assertTrue(all(r['estimated'] for r in items))
        legacy=copy.deepcopy(self.spec); legacy['openings'][0].pop('estimated')
        b2, _, _=self.render(legacy)
        self.assertEqual([r['c'] for r in b.rows],[r['c'] for r in b2.rows])
        self.assertFalse(any(r.get('estimated') for r in b2.rows))

    def test_patch_plan_writes_only_changed_rows(self):
        self.spec['walls'] = [{'room': 'WC', 'lantai': 'Lantai 1', 'parts': {'putih': 12.4}}]
        self.spec['bab'][0]['rows'] = [{'type': 'wall_plaster'}, {'type': 'wall_finish'}]
        b = Builder(copy.deepcopy(self.spec), self.ahs).build()
        _, prices = build_audit(self.spec, b, 'RAB')
        same, changed, want = plan_patch(b, [], 'Audit', prices)
        live = [[str(v).replace(',', ';') if isinstance(v, str) else v for v in r] for r in want]   # locale ; di Sheet
        self.assertEqual(plan_patch(b, live, 'Audit', prices)[:2], (True, []))
        spec2 = copy.deepcopy(self.spec); spec2['walls'][0]['parts']['putih'] = 13.0
        b2 = Builder(spec2, self.ahs).build()
        same, changed, _ = plan_patch(b2, live, 'Audit', prices)
        self.assertTrue(same)
        self.assertTrue(changed and all(b2.rows[i]['k'] not in ('bab', 'total') for i in changed))

class TipeTests(unittest.TestCase):
    """baris bertipe `tipe` / `tipe_bab`: volume dari elemen model beratribut serasa + Katalog Tipe"""
    def setUp(self):
        self.kat = {'tipe': {'K15': {'kode': 'K15', 'nama': 'Kolom praktis 15/15', 'tulangan': '4P8 S6-200'},
                             'W-HB12': {'kode': 'W-HB12', 'nama': 'Dinding hebel 12,5'}},
                    'komponen': [{'tipe': 'K15', 'slug': 'beton', 'bab': 'III', 'urut': 3, 'pekerjaan': 'Kolom - Beton', 'uraian_ahs': 'Beton', 'ukur': 'm3', 'sat': 'm3'},
                                 {'tipe': 'K15', 'slug': 'bek', 'bab': 'III', 'urut': 1, 'pekerjaan': 'Kolom - Bekisting', 'sumber': 'AUDIT', 'analisa': 'BP2', 'ukur': 'bek_kolom', 'sat': 'm2'},
                                 {'tipe': 'K15', 'slug': 'besi', 'bab': 'III', 'urut': 2, 'pekerjaan': 'Kolom - Besi', 'uraian_ahs': 'Besi', 'ukur': 'kg', 'sat': 'kg'},
                                 {'tipe': 'W-HB12', 'slug': 'pas', 'bab': 'IV', 'pekerjaan': 'Pasangan', 'uraian_ahs': 'Hebel', 'ukur': 'm2'},
                                 {'tipe': 'W-HB12', 'slug': 'aci', 'bab': 'IV', 'pekerjaan': 'Acian', 'uraian_ahs': 'Acian', 'ukur': 'm2_2muka'}],
                    'analisa': [{'code': 'BP2', 'name': 'Bekisting kolom', 'sat': 'm2', 'components': [{'name': 'Papan', 'sat': 'm3', 'koef': 0.011, 'price': 2500000}]}]}
        self.el = [{'kode': 'K15-L000-A1', 'tipe': 'K15', 'ruang': 'Rumah', 'vol': 0.0675, 'dims': [3.0, 0.15, 0.15], 'hz': 3.0},
                   {'kode': 'K15-L000-A2', 'tipe': 'K15', 'ruang': 'Dapur', 'vol': 0.0675, 'dims': [3.0, 0.15, 0.15], 'hz': 3.0},
                   {'kode': 'W-HB12-L000-A', 'tipe': 'W-HB12', 'ruang': 'Rumah', 'vol': 1.25, 'dims': [4.0, 2.5, 0.125], 'hz': 2.5}]
        self.ahs = Ahs([{'u': u, 's': 'm2', 'h': 1, 'c': u} for u in ['Beton', 'Besi', 'Hebel', 'Acian']])

    def spec(self, rows):
        return {'project': {'title': 'T', 'tab': 'RAB'}, 'walls': [], 'openings': [], 'audit': [], 'wall_specs': {},
                'serasa': {'elements': self.el, 'katalog': self.kat}, 'bab': [{'no': 'III', 'title': 'Struktur', 'rows': rows}]}

    def test_tipe_rows_sum_elements_with_filter(self):
        b = Builder(self.spec([{'type': 'tipe', 'komp': 'K15/beton', 'uraian': 'Kolom - Beton', 'ruang': 'Kolom rumah', 'where': {'ruang': 'Rumah'}},
                               {'type': 'tipe', 'komp': 'K15/bek', 'ruang': 'Semua kolom'},
                               {'type': 'tipe', 'komp': 'W-HB12/aci'}]), self.ahs).build()
        self.assertFalse([e for e in b.errors if not e.startswith('PERINGATAN')], b.errors)
        data = [r for r in b.rows if r['k'] in ('ahs', 'audit')]
        self.assertEqual([r['c'][7] for r in data], [0.07, 3.6, 20.0])
        self.assertEqual(data[1]['c'][4], 'BP2')            # analisa katalog masuk Audit
        self.assertIn('K15-L000-A1', data[0]['src']['detail'])
        self.assertEqual(data[0]['c'][2], 'Kolom rumah')

    def test_tipe_bab_and_bbs_kg(self):
        b = Builder(self.spec([{'type': 'tipe_bab'}]), self.ahs).build()
        data = [r for r in b.rows if r['k'] in ('ahs', 'audit')]
        self.assertEqual([r['c'][1] for r in data], ['Kolom - Bekisting', 'Kolom - Besi', 'Kolom - Beton'])
        import tipe_qty
        bb = tipe_qty.bbs(self.el, tipe_qty.norm_katalog(self.kat))
        self.assertAlmostEqual(data[1]['c'][7], round(bb['total_kg'], 2))
        self.assertEqual({r['d'] for r in bb['rekap']}, {6, 8})
        # 4 x (3 + 0,6) m x 0,3946 kg/m x 2 kolom
        self.assertAlmostEqual(sum(r['kg'] for r in bb['rows'] if r['d'] == 8), 2 * 4 * 3.6 * 0.0061654 * 64, places=2)

    def test_unknown_komp_is_error_not_crash(self):
        b = Builder(self.spec([{'type': 'tipe', 'komp': 'X/y'}]), self.ahs).build()
        self.assertTrue(any('X/y' in e for e in b.errors))

    def test_parse_tulangan(self):
        import tipe_qty
        self.assertEqual(tipe_qty.parse_tulangan('4Ø8 + Ø6-200'), {'pokok': [(4, 8, 'P')], 'sengkang': [(6, 0.2)]})
        self.assertEqual(tipe_qty.parse_tulangan('4D10; S8-150'), {'pokok': [(4, 10, 'D')], 'sengkang': [(8, 0.15)]})

    def test_bbs_param_stek_cocok_rumus_lama(self):
        """kolom 'stek=40; kait=5' = rumus RAB lama 4*(L+0,8) + (ceil(L/0,2)+1)*(2(b-0,05)+2(h-0,05)+0,10)"""
        prm = tipe_qty.parse_bbs_param('stek=40; kait=5')
        self.assertEqual(prm, {'tambah_pokok': 0.4, 'kait_sengkang': 0.05})
        L = 2.5
        rows = tipe_qty.bbs_element({'kode': 'k', 'tipe': 'K15', 'dims': [L, 0.15, 0.15]}, {'tulangan': '4P8 S6-200'}, prm)
        kg = sum(r['kg'] for r in rows)
        lama = 4 * (L + 0.8) * tipe_qty.STEEL * 64 + (math.ceil(L / 0.2) + 1) * (4 * 0.10 + 0.10) * tipe_qty.STEEL * 36
        self.assertAlmostEqual(kg, lama, places=2)

    def test_cek_dimensi(self):
        kat = tipe_qty.norm_katalog({'tipe': {'K15': {'dim': '15x15'}, 'W': {'dim': '12,5'}, 'X': {}}})
        els = [{'kode': 'a', 'tipe': 'K15', 'dims': [2.6, 0.138, 0.15]}, {'kode': 'b', 'tipe': 'K15', 'dims': [2.6, 0.15, 0.152]},
               {'kode': 'c', 'tipe': 'W', 'dims': [3, 2.6, 0.125]}, {'kode': 'd', 'tipe': 'X', 'dims': [1, 1, 1]}]
        r = tipe_qty.cek_dimensi(els, kat)
        self.assertEqual([x['kode'] for x in r['beda']], ['a'])
        self.assertEqual(r['beda'][0]['model'], '15x13.8')
        self.assertEqual(r['per_tipe']['K15']['beda'], 1)

    def test_tipe_bab_baris_elemen(self):
        kat = {'tipe': {'J2': {'kode': 'J2', 'nama': 'Jendela 120x120'}},
               'komponen': [{'tipe': 'J2', 'slug': 'unit', 'bab': 'V', 'pekerjaan': 'Jendela', 'uraian_ahs': 'Jendela', 'ukur': 'unit', 'sat': 'unit', 'baris': 'elemen'}]}
        el = [{'kode': 'J2-L000-B2', 'tipe': 'J2', 'lokasi': 'Kamar > Samping Kanan', 'dims': [1.2, 1.2, 0.05]},
              {'kode': 'J2-L000-B1', 'tipe': 'J2', 'ruang': 'Kamar > Teras Samping', 'dims': [1.2, 1.2, 0.05]}]
        spec = {'project': {'title': 'Uji', 'tab': 'RAB'}, 'walls': [], 'openings': [], 'audit': [], 'wall_specs': {},
                'serasa': {'elements': el, 'katalog': kat}, 'bab': [{'no': 'V', 'title': 'Kusen', 'rows': [{'type': 'tipe_bab'}]}]}
        b = Builder(spec, Ahs([{'u': 'Jendela', 's': 'unit', 'h': 1000, 'c': 'J'}])).build()
        rows = [r['c'] for r in b.rows if r['k'] == 'ahs']
        self.assertEqual([(c[2], c[7]) for c in rows], [('Kamar > Teras Samping', 1.0), ('Kamar > Samping Kanan', 1.0)])


class LuasDindingTests(unittest.TestCase):
    """Usulan 10 (18 Des 2026): dinding L, U, dan miring tidak boleh dibagi sisi terkecil kotak batas."""
    def _luas(self, e, kat):
        import tipe_qty
        k = tipe_qty.norm_katalog(kat)
        td = tipe_qty.TipeData([e], k)
        return td.qty({'tipe': e['tipe'], 'ukur': 'm2', 'koef': 1.0})[0]

    def test_dinding_lurus_tetap(self):
        e = {'kode': 'W1', 'tipe': 'W-HB15', 'dims': [4, 3, 0.15], 'vol': 1.8}
        self.assertAlmostEqual(self._luas(e, {'tipe': {'W-HB15': {'dim': '15'}}, 'komponen': []}), 12.0, 6)

    def test_dinding_l_pakai_tebal_tipe(self):
        vol = (4 + 3 - 0.15) * 0.15 * 3                     # kaki 4 m dan 3 m, tebal 15 cm, tinggi 3 m
        e = {'kode': 'W2', 'tipe': 'W-HB15', 'dims': [4, 3, 3], 'vol': vol}
        self.assertAlmostEqual(self._luas(e, {'tipe': {'W-HB15': {'dim': '15'}}, 'komponen': []}), 6.85 * 3, 6)

    def test_dinding_l_tanpa_tebal_tipe_pakai_muka_tegak(self):
        vol = (4 + 3 - 0.15) * 0.15 * 3
        side = 2 * 6.85 * 3 + 2 * 0.15 * 3
        e = {'kode': 'W3', 'tipe': 'W-X', 'dims': [4, 3, 3], 'vol': vol, 'side': side}
        self.assertAlmostEqual(self._luas(e, {'tipe': {'W-X': {}}, 'komponen': []}), side / 2, 6)

    def test_kolom_tidak_terpengaruh(self):
        import tipe_qty
        v, _ = tipe_qty.evars({'dims': [3, 0.15, 0.15], 'vol': 0.0675}, 0.0, tipe_qty.tebal_tipe({'dim': '15x15'}))
        self.assertAlmostEqual(v['c'], 0.15, 9)

if __name__=='__main__': unittest.main()
