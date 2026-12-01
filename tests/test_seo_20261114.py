import unittest, urllib.request, xml.etree.ElementTree as ET
import json
import test_seo_20261028 as soporte
class ServidorSEO(unittest.TestCase):
 setUpClass = classmethod(soporte.SeoPublico.setUpClass.__func__)
 tearDownClass = classmethod(soporte.SeoPublico.tearDownClass.__func__)
 html = soporte.SeoPublico.html
class SeoNoviembre(ServidorSEO):
 def test_producto(self):self.assertTrue(self.html('/').select('a[href="/app-contable"]'))
 def test_urls(self):self.assertFalse([a['href'] for a in self.html('/').select('a[href]') if a['href'].endswith('.html')])
 def test_plazos(self):self.assertNotIn('obliga a todos los negocios a emitir e-CF a partir de noviembre 2026',self.html('/blog/miscuentas-vs-alegra').get_text())
 def test_mes(self):self.assertNotIn('no lo dejes para octubre',self.html('/blog/prorroga-ecf-15-noviembre-2026').get_text())

class ComparativaActual(ServidorSEO):
 def test_fuente_y_sin_equivalencia_falsa(self):
  p=self.html('/blog/miscuentas-vs-alegra');t=p.get_text(' ',strip=True)
  self.assertTrue(p.select('a[href="https://www.alegra.com/rdominicana/precios/"]'))
  self.assertIn('14 de noviembre de 2026',t)
  for x in ['90% de lo que necesitas','un 34%','USD$29 × 5','más usado en República Dominicana']:
   self.assertNotIn(x,t)
 def test_guias_conectan_producto(self):
  for slug,target in [('como-hacer-606-607-dgii','/app-contable'),('software-contable-republica-dominicana','/contadores')]:
   self.assertTrue(self.html('/blog/'+slug).select('a[href="'+target+'"]'))

class SeoDiciembre(ServidorSEO):
    # Frases que presentan el 15-nov-2026 como plazo vigente/vencido. Las menciones
    # HISTORICAS ("la prorroga del Aviso 06-26 vencio el 15 de noviembre de 2026") no
    # estan aqui y siguen permitidas.
    FRASES_ECF = ["Fecha límite: 15 nov 2026", "15 nov 2026",
        "El plazo del e-CF venció el 15 de noviembre de 2026",
        "El plazo venció el 15 de noviembre de 2026",
        "tienes hasta el 15 de noviembre de 2026",
        "tu fecha límite es la misma", "estás fuera de la norma",
        "el plazo del 15 de noviembre no se extiende", "Dentro de plazo"]
    def paginas(self):
        with urllib.request.urlopen(self.base + '/sitemap.xml', timeout=5) as r:
            root = ET.fromstring(r.read())
        ns = {'x': 'http://www.sitemaps.org/schemas/sitemap/0.9'}
        return [u.find('x:loc', ns).text.replace('https://miscuentasrd.com', '') or '/'
                for u in root.findall('x:url', ns)]
    def test_ninguna_pagina_afirma_fecha_ecf_vieja(self):
        for slug in self.paginas():
            t = self.html(slug).get_text(' ', strip=True)
            for frase in self.FRASES_ECF:
                self.assertNotIn(frase, t, slug)
    def test_ecf_dice_primer_trimestre_2027(self):
        for slug in ['/ecf', '/calculadora-ecf', '/blog/ecf-plazo-vencido-que-hacer',
                      '/blog/guia-ecf-republica-dominicana-2026', '/blog/prorroga-ecf-15-noviembre-2026',
                      '/blog/como-habilitarse-facturador-electronico-dgii',
                      '/blog/facturador-gratuito-dgii-software-contable',
                      '/blog/que-es-el-ncf-republica-dominicana']:
            self.assertIn('primer trimestre de 2027', self.html(slug).get_text(' ', strip=True), slug)
    def test_precios_anuales(self):
        for slug in ['/', '/precios']:
            t = self.html(slug).get_text(' ', strip=True)
            self.assertIn('US$190', t, slug)
            self.assertIn('US$490', t, slug)
    def test_llms_sin_pesos_ni_bash(self):
        with urllib.request.urlopen(self.base + '/llms.txt', timeout=5) as r:
            t = r.read().decode('utf-8')
        self.assertNotIn('RD$', t)
        self.assertNotIn('/bin/bash', t)
        for x in ['US$0', 'US$19', 'US$49', 'US$190', 'US$490', '2026-12-01']:
            self.assertIn(x, t)

    def test_precios_product_jsonld_sin_avisos(self):
        # 1-dic-2026: Search Console marco 2 avisos en /precios (fragmentos de
        # producto no critico + ficha de comercio no valida). Google exige `image`
        # en Product, `availability` en cada Offer y price > 0 en merchant listings.
        p = self.html('/precios')
        productos = []
        for s in p.find_all('script', type='application/ld+json'):
            try:
                d = json.loads(s.string or '')
            except ValueError:
                continue
            if isinstance(d, dict) and d.get('@type') == 'Product':
                productos.append(d)
        self.assertEqual(len(productos), 1, 'se esperaba 1 JSON-LD Product en /precios')
        prod = productos[0]
        self.assertTrue(prod.get('image'), 'Product sin image (requerido para merchant listing)')
        ofertas = prod.get('offers') or []
        self.assertEqual(sorted(str(o.get('price')) for o in ofertas), ['19', '190', '49', '490'])
        for o in ofertas:
            self.assertGreater(float(o['price']), 0, o.get('name'))
            self.assertEqual(o.get('availability'), 'https://schema.org/InStock', o.get('name'))
            self.assertEqual(o.get('priceCurrency'), 'USD', o.get('name'))

    # Punto ciego de la revision 1-dic-2026 (observacion nº 1): los 16 tests
    # pasaban pese a que dos articulos amenazaban con multas/sanciones por no
    # haberse habilitado, sin acotar a medianos/Grandes ni al anuncio DGII del
    # 30-nov-2026 (sin sanciones para los no incorporados, plazos T1-2027).
    FRASES_SANCION_SIN_ACOTAR = ["estabas fuera de plazo",
        "completa la certificación antes de la fecha aplicable",
        "Qué pasa si dejas vencer el plazo",
        "Los comprobantes serie B no sustituyen al e-CF cuando tu plazo ya venció",
        "No sustituyen al e-CF si tu fecha ya venció. La inactivación de NCF"]
    def test_sanciones_ecf_sin_amenaza_sin_acotar(self):
        for slug in self.paginas():
            t = self.html(slug).get_text(' ', strip=True)
            for frase in self.FRASES_SANCION_SIN_ACOTAR:
                self.assertNotIn(frase, t, slug)
    def test_sanciones_ecf_acotadas_con_anuncio_30nov(self):
        t = self.html('/blog/prorroga-ecf-15-noviembre-2026').get_text(' ', strip=True)
        i = t.find('¿Puedo seguir con comprobantes serie B')
        self.assertGreater(i, -1)
        self.assertIn('primer trimestre de 2027', t[i:i+600])
        g = self.html('/blog/guia-ecf-republica-dominicana-2026').get_text(' ', strip=True)
        j = g.find('¿Qué pasa si no migro')
        self.assertGreater(j, -1)
        self.assertTrue('sin sanciones' in g[j:j+1200] or 'no hay sanciones' in g[j:j+1200])
