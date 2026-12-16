-- ITJ Perfumaria. Banco MySQL ou MariaDB já criado e selecionado no hPanel.
-- Instalação inicial. O script não apaga registros nem redefine valores já salvos.
SET NAMES utf8mb4;
CREATE TABLE IF NOT EXISTS itj_products (
  id INT UNSIGNED PRIMARY KEY,
  name VARCHAR(140) NOT NULL,
  brand VARCHAR(100) NOT NULL,
  price_cents INT UNSIGNED NOT NULL,
  discount TINYINT UNSIGNED NOT NULL DEFAULT 0,
  discount_scope VARCHAR(12) NOT NULL DEFAULT 'cash_pix',
  family VARCHAR(100) NOT NULL,
  notes TEXT NOT NULL,
  description TEXT NOT NULL,
  stock INT UNSIGNED NULL,
  active TINYINT(1) NOT NULL DEFAULT 1,
  version INT UNSIGNED NOT NULL DEFAULT 1,
  image_path VARCHAR(255) NOT NULL,
  source_url TEXT NULL,
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  CHECK (price_cents > 0 AND discount <= 100 AND active IN (0,1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS itj_stock_movements (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  product_id INT UNSIGNED NOT NULL,
  previous_stock INT UNSIGNED NULL,
  new_stock INT UNSIGNED NULL,
  changed_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  CONSTRAINT itj_stock_product FOREIGN KEY (product_id) REFERENCES itj_products(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS itj_financial_entries (
  id INT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  direction VARCHAR(8) NOT NULL,
  description VARCHAR(180) NOT NULL,
  category VARCHAR(100) NOT NULL,
  amount_cents INT UNSIGNED NOT NULL,
  entry_date DATE NOT NULL,
  status VARCHAR(12) NOT NULL,
  payment_method VARCHAR(16) NOT NULL,
  notes TEXT NOT NULL,
  version INT UNSIGNED NOT NULL DEFAULT 1,
  created_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  updated_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  KEY itj_financial_date (entry_date),
  CHECK (amount_cents > 0 AND direction IN ('income','expense') AND status IN ('pending','paid','cancelled'))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS itj_financial_history (
  id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
  entry_id INT UNSIGNED NOT NULL,
  action VARCHAR(12) NOT NULL,
  before_data LONGTEXT NULL,
  after_data LONGTEXT NOT NULL,
  changed_at DATETIME(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3),
  CONSTRAINT itj_financial_entry FOREIGN KEY (entry_id) REFERENCES itj_financial_entries(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
CREATE TABLE IF NOT EXISTS itj_admin_sessions (
  token_hash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
  expires_at DATETIME NOT NULL,
  KEY itj_expiry (expires_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
CREATE TABLE IF NOT EXISTS itj_login_limits (
  client_hash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
  window_start DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  attempts INT UNSIGNED NOT NULL DEFAULT 1,
  KEY itj_login_window (window_start)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
-- visited_at é a hora civil de São Paulo. Os carimbos de auditoria usam UTC.
CREATE TABLE IF NOT EXISTS itj_traffic (
  event_id CHAR(36) CHARACTER SET ascii COLLATE ascii_bin PRIMARY KEY,
  visitor_hash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  session_hash CHAR(64) CHARACTER SET ascii COLLATE ascii_bin NOT NULL,
  visited_at DATETIME(3) NOT NULL,
  country VARCHAR(2) NOT NULL DEFAULT '',
  region VARCHAR(100) NOT NULL DEFAULT '',
  city VARCHAR(120) NOT NULL DEFAULT '',
  device VARCHAR(12) NOT NULL DEFAULT 'unknown',
  KEY itj_traffic_date (visited_at),
  KEY itj_visitor_date (visitor_hash,visited_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
INSERT INTO itj_products (id, name, brand, price_cents, discount, discount_scope, family, notes, description, active, version, stock, image_path, updated_at, source_url) VALUES
(1, 'Elixir', 'Rayhaan', 27800, 5, 'cash_pix', 'Ambarado aromático amadeirado', 'Cítricos e menta; Lavanda e benjoim; Baunilha', '', 1, 2, NULL, '/images/catalogue/1.webp', '2026-12-14 02:31:14.923', 'https://rayhaanperfumes.eu/products/elixir'),
(2, 'Obsidian', 'Rayhaan', 27800, 5, 'cash_pix', 'Amadeirado', 'Íris, oud, couro e cedro (notas destacadas pela marca)', '', 1, 2, NULL, '/images/catalogue/2.webp', '2026-12-14 02:31:14.923', 'https://rayhaanperfumes.eu/products/rayhaan-obsidian'),
(3, 'Sitar', 'Mawwal', 37500, 0, 'cash_pix', 'Floral frutado', 'Champanhe rosé e pimenta rosa; Flor de pêssego e rosa; Almíscar branco e notas amadeiradas', '', 1, 2, NULL, '/images/catalogue/3.webp', '2026-12-14 02:31:14.923', 'https://mawwal.com/products/sitar'),
(4, 'Royal Spices', 'Mawwal', 41800, 0, 'cash_pix', 'Especiado gourmand', 'Cardamomo, flor de laranjeira e attar de açafrão; Masala chai e elemi; Absoluto de baunilha, vetiver de Java e oud', '', 1, 2, NULL, '/images/catalogue/4.webp', '2026-12-14 02:31:14.923', 'https://mawwal.com/products/perfume-mawwal-royal-spices-unissex-100ml-eau-de-parfum'),
(5, 'Dubai’s Chocolate Caramel', 'Mawwal', 34800, 0, 'cash_pix', 'Gourmand', 'Banana, maçã, pêssego, pistache, sorvete, bergamota e avelã; Cravo, flor de laranjeira e morango; Baunilha, chocolate, patchouli, marshmallow, algodão-doce, caramelo e fava tonka', '', 1, 2, NULL, '/images/catalogue/5.webp', '2026-12-14 02:31:14.923', 'https://mawwal.com/products/perfume-mawwal-caramelo-unissex-100ml-eau-de-parfum'),
(6, 'Close Intention', 'Eudora', 18900, 5, 'cash_pix', 'Fougère oriental', 'Menta, notas amadeiradas quentes e praliné (acordes destacados pela marca)', '', 1, 2, NULL, '/images/catalogue/6.webp', '2026-12-14 02:31:14.923', 'https://www.eudora.com.br/produto/close-intention-desodorante-colonia-100ml'),
(7, 'Supremacy Collector’s Edition', 'Afnan', 48400, 0, 'cash_pix', 'Floral frutado amadeirado ambarado', 'Abacaxi, bergamota, maçã e flores brancas; Flor de laranjeira, bétula e âmbar; Musgo de carvalho, almíscar e âmbar cinzento', '', 1, 3, NULL, '/images/catalogue/7.webp', '2026-12-14 02:31:14.923', 'https://us.afnan.com/products/supremacy-collectors-edition'),
(8, 'Khamrah Qahwa', 'Lattafa', 31000, 0, 'cash_pix', 'Gourmand especiado', 'Canela, cardamomo e gengibre; Praliné, frutas cristalizadas e flores brancas; Café, baunilha, fava tonka, benjoim e almíscar', '', 1, 2, NULL, '/images/catalogue/8.webp', '2026-12-14 02:31:14.923', 'https://lattafa.com/product/khamrah-qahwa/'),
(9, 'Opulent Dubai', 'Lattafa', 26300, 0, 'cash_pix', 'A confirmar', 'Limão, gengibre, toranja e manga; Jasmim, violeta e cedro; Âmbar cinzento, madeiras, musgo de carvalho e benjoim', '', 1, 2, NULL, '/images/catalogue/9.webp', '2026-12-14 02:31:14.923', 'https://lattafa.com/product/opulent-dubai/'),
(10, 'Sabah Al Ward', 'Al Wataniah', 28900, 0, 'cash_pix', 'Frutado gourmand floral', 'Mandarina e pimenta rosa; Cacau, flor de laranjeira e jasmim sambac; Baunilha, fava tonka e patchouli', '', 1, 2, NULL, '/images/catalogue/10.webp', '2026-12-14 02:31:14.923', 'https://www.alwataniah.com/products/sabah-al-ward'),
(11, 'Muharib', 'Maison Asrar', 48200, 5, 'cash', 'Aromático especiado', 'Limão, bergamota e lavandin; Caxemira, canela e mel; Fava tonka, jasmim e tabaco', 'Eau de Parfum, 100 ml. Cartão em até 3x sem juros; desconto de 5% somente em dinheiro, conforme anúncio.', 1, 2, NULL, '/images/catalogue/11.webp', '2026-12-14 02:31:14.923', 'https://maisonasrar.com/products/muharib'),
(12, 'Rayyan', 'Maison Salem', 29100, 0, 'cash_pix', 'Fougère amadeirado', 'Maçã, gengibre e bergamota; Sálvia, bagas de zimbro e gerânio; Madeira de âmbar, fava tonka, cedro, vetiver e olíbano', '', 1, 2, NULL, '/images/catalogue/12.webp', '2026-12-14 02:31:14.923', 'https://catalogo.maisonsalem.com.br/'),
(13, 'Faris Zahir', 'Maison Salem', 34900, 0, 'cash_pix', 'Chipre frutado', 'Abacaxi, limão, toranja, bergamota e groselha preta; Canela, cardamomo e gengibre; Vetiver do Haiti, patchouli e notas amadeiradas', 'Marca a confirmar.', 1, 2, NULL, '/images/catalogue/13.webp', '2026-12-14 02:31:14.923', 'https://catalogo.maisonsalem.com.br/'),
(14, 'Emir Noir', 'Rasasi', 33900, 0, 'cash_pix', 'A confirmar', 'Limão, toranja, cardamomo e gengibre; Lírio-do-vale, cedro, sândalo e madeiras secas; Musgo, fava tonka e couro', 'Eau de Parfum masculino, 100 ml (volume confirmado pela loja).', 1, 2, NULL, '/images/catalogue/14.webp', '2026-12-14 12:09:39.302', NULL),
(15, 'Suhailah', 'Maison Salem', 29800, 0, 'cash_pix', 'Oriental gourmand', 'Framboesa, morango, cereja amarga, amora e mirtilo; Violeta e jasmim; Musgo de carvalho, âmbar, baunilha, almíscar e madeiras', '', 1, 2, NULL, '/images/catalogue/15.webp', '2026-12-14 02:31:14.923', 'https://catalogo.maisonsalem.com.br/'),
(16, 'Murbah', 'Maison Salem', 32800, 0, 'cash_pix', 'Oriental gourmand', 'Laranja e limão da Sicília, bergamota da Calábria; Frutas mediterrâneas; Âmbar, baunilha de Madagascar e almíscar branco', '', 1, 2, NULL, '/images/catalogue/16.webp', '2026-12-14 02:31:14.923', 'https://catalogo.maisonsalem.com.br/'),
(17, 'Corium', 'Rayhaan', 33200, 0, 'cash_pix', 'Couro', 'Castanha, sálvia e couro (notas destacadas pela marca)', 'Eau de Parfum, Leather Collection.', 1, 2, NULL, '/images/catalogue/17.webp', '2026-12-14 02:31:14.923', 'https://rayhaanperfumes.eu/products/corium'),
(18, 'Royal Feminino', 'Eudora', 14800, 0, 'cash_pix', 'Oriental floral', 'Pimenta vermelha, bergamota e toranja; Acorde The Palace, jasmim, cereal e mel; Baunilha, almíscar, âmbar, couro, camurça e sândalo', 'Desodorante colônia feminino, 100 ml. Frasco roxo em degradê com tampa dourada em formato de coroa.', 1, 3, NULL, '/images/catalogue/18.webp', '2026-12-14 12:09:39.302', 'https://www.eudora.com.br/produto/eudora-royal-desodorante-colonia-feminino-100ml'),
(19, 'Zuhoor', 'Mawwal', 29800, 0, 'cash_pix', 'Floral ambarado', 'Laranja sanguínea e tangerina; Flor de laranjeira, jasmim, gardênia, pêssego e âmbar; Patchouli, alcaçuz e caramelo', 'Eau de Parfum feminino, 100 ml. Versão Zuhoor tradicional, com frasco e caixa em tons de vinho e detalhes dourados, conforme referência enviada.', 1, 3, NULL, '/images/catalogue/19.webp', '2026-12-14 12:09:39.302', 'https://mawwal.com/products/zuhoor'),
(20, 'Vittoro', 'Porto Aroma', 39800, 0, 'cash_pix', 'Aromático fougère amadeirado', 'Lavanda, bergamota e limão; Mel, jasmim, canela e madeira de caxemira; Tabaco, fava tonka e baunilha', 'Perfume brasileiro, inspirado no Naxos de Xerjoff, conforme anúncio. Marca a confirmar.', 1, 2, NULL, '/images/catalogue/20.webp', '2026-12-14 02:31:14.923', 'https://www.portoaroma.com.br/perfumes-de-nicho/perfume-vittoro-100ml-nicho-inspirado-no-naxos'),
(21, 'Kit Kiss Me Cabernet', 'Eudora', 13800, 0, 'cash_pix', 'Oriental floral', 'Uva Cabernet açucarada, jasmim e baunilha (notas do anúncio; pirâmide a confirmar)', 'Kit com fragrância e loção hidratante corporal de 100 ml, conforme anúncio.', 1, 2, NULL, '/images/catalogue/21.webp', '2026-12-14 02:31:14.923', 'https://www.eudora.com.br/produto/kit-presente-natal-eudora-kiss-me-cabernet-2-itens'),
(22, 'The Blend Amber Saffron', 'O Boticário', 38200, 0, 'cash_pix', 'Oriental especiado', 'Açafrão e âmbar (notas destacadas pela marca)', 'Eau de Parfum, 100 ml.', 1, 2, NULL, '/images/catalogue/22.webp', '2026-12-14 02:31:14.923', 'https://www.boticario.com.br/produto/the-blend-amber-saffron-eau-de-parfum-100ml'),
(23, 'Terra', 'Rayhaan', 28200, 0, 'cash_pix', 'A confirmar', 'Perfil terroso e sofisticado; pirâmide olfativa a confirmar', '', 0, 3, NULL, '/images/catalogue/23.webp', '2026-12-14 22:30:14.148', 'https://rayhaanperfumes.eu/products/rayhaan-terra'),
(24, 'Pharaoh', 'Rayhaan', 31000, 0, 'cash_pix', 'A confirmar', 'Baunilha (nota destacada pela marca); pirâmide completa a confirmar', 'Eau de Parfum. Cartão em até 3x sem juros, conforme anúncio. O preço à vista precisa ser confirmado com a loja, pois o valor e o percentual de desconto impressos no anúncio divergem.', 1, 2, NULL, '/images/catalogue/24.webp', '2026-12-14 02:31:14.923', 'https://rayhaanperfumes.eu/products/rayhaan-pharaoh'),
(25, 'Asad Elixir', 'Lattafa', 38000, 5, 'cash', 'A confirmar', 'Pimenta rosa, açafrão e toranja; Tabaco, cedro e baunilha; Patchouli, olíbano, cashmeran e âmbar seco', 'Cartão em 3x sem juros; desconto de 5% somente em dinheiro, conforme anúncio.', 1, 2, NULL, '/images/catalogue/25.webp', '2026-12-14 02:31:14.923', 'https://lattafa.com/product/asad-elixir/'),
(26, 'Malikat Al Arab', 'Manasik', 24800, 0, 'cash_pix', 'Floral amadeirado', 'Cítricos e especiarias; Rosa, jasmim e flores brancas; Madeiras, âmbar, almíscar e baunilha', 'Eau de Parfum, 100 ml. Cartão parcelado, Pix ou dinheiro. Notas conferidas em catálogo comercial.', 1, 1, NULL, '/images/catalogue/26.webp', '2026-12-14 22:30:14.148', 'https://zahratparfums.com.br/produto/manasik-malikat-al-arab-100ml-feminino'),
(27, 'Tharwah Gold', 'Isabelle La Belle', 21000, 0, 'cash_pix', 'Floral ambarado', 'Lavanda e bergamota; Flor de laranjeira e jasmim egípcio; Baunilha, âmbar e vetiver', 'Perfume Isabelle La Belle, 100 ml, referência olfativa Tharwah Gold; não é o Tharwah Gold da Lattafa. Notas conforme anúncio enviado, a confirmar com a marca. Cartão parcelado, Pix ou dinheiro.', 1, 1, NULL, '/images/catalogue/27.webp', '2026-12-14 22:30:14.148', 'https://isabellelabelleoficial.com.br/produtos/perfume-tharwah-gold-lattafa-100ml-isabelle-la-belle-go2h4/'),
(28, 'Toleen', 'Lattafa — Niche Emarati', 42200, 0, 'cash_pix', 'Floral ambarado', 'Gengibre, pera e rosa; Ambroxan e flor de laranjeira; Âmbar e almíscar', 'Eau de Parfum. Grafia e notas conforme ficha Lattafa; volume a confirmar na embalagem. Cartão em 3x sem juros. Pix ou dinheiro: 50% de entrada e restante em 2 vezes com acréscimo, a confirmar com a loja.', 1, 1, NULL, '/images/catalogue/28.webp', '2026-12-14 22:30:14.148', 'https://lattafa.com/product/toleen/'),
(29, 'Angham', 'Lattafa', 29600, 0, 'cash_pix', 'Aromático gourmand', 'Gengibre, mandarina e pimenta rosa; Lavanda, praliné, cacau e jasmim; Baunilha, âmbar e almíscar', 'Eau de Parfum, 100 ml. Notas conforme catálogo oficial. Cartão parcelado, Pix ou dinheiro.', 1, 1, NULL, '/images/catalogue/29.webp', '2026-12-14 22:30:14.148', 'https://www.lattafa-usa.com/products/angham'),
(30, 'Ameerat Al Arab', 'Asdaaf (Lattafa)', 26700, 0, 'cash_pix', 'Oriental amadeirado', 'Manjericão, cardamomo e menta; Madressilva e lavanda; Açafrão, pimenta e jasmim', 'Eau de Parfum, 100 ml. Notas conforme ficha oficial Lattafa. Cartão em 3x sem juros, Pix ou dinheiro.', 1, 1, NULL, '/images/catalogue/30.webp', '2026-12-14 22:30:14.148', 'https://lattafa.com/product/ameerat-al-arab/'),
(31, 'Luminous Vivid', 'Maison Alhambra', 28700, 0, 'cash_pix', 'Cítrico aromático', 'Laranja, bergamota, limão e mandarina; Flor de laranjeira, jasmim e lavanda; Cedro, patchouli, âmbar e almíscar', 'Eau de Parfum, 100 ml. Sob encomenda: 50% de entrada e restante na entrega. Cartão em até 3x sem juros. Anúncio informa 5% à vista no Pix ou dinheiro; confirmar se R$ 287,00 já inclui o desconto. Notas conforme anúncio, a confirmar. Prazo de postagem a combinar.', 1, 1, NULL, '/images/catalogue/31.webp', '2026-12-14 22:30:14.148', 'https://fonsecatem.com.br/produtos/luminous-vivid-100ml-maison-alhambra-13v0h/'),
(32, 'Hawas Black', 'Rasasi', 31600, 0, 'cash_pix', 'Aromático frutado amadeirado', 'Bergamota, abacaxi e toranja; Cedro, patchouli e jasmim; Musgo de carvalho, madeiras e âmbar', 'Eau de Parfum masculino, 100 ml. Notas conforme fabricante. Cartão em 3x sem juros, Pix ou dinheiro à vista; condição de entrada de 50% e saldo em 2 vezes a confirmar com a loja.', 1, 1, NULL, '/images/catalogue/32.webp', '2026-12-14 22:30:14.148', 'https://www.rasasiexclusive.com/products/rasasi-hawas-black-men'),
(33, 'Antique', 'Lattafa — Niche Emarati', 39900, 0, 'cash_pix', 'Ambarado amadeirado', 'Cardamomo, figo, coco e chá preto; Íris, vetiver e jasmim; Âmbar, sândalo, fava tonka, caramelo e almíscar', 'Eau de Parfum, 100 ml. Notas conforme fabricante. Cartão em 3x sem juros; Pix ou dinheiro com 50% de entrada e restante em 2 vezes, conforme anúncio e confirmação da loja.', 1, 1, NULL, '/images/catalogue/33.webp', '2026-12-14 22:30:14.148', 'https://lattafa.com/product/antique/')
ON DUPLICATE KEY UPDATE id = id;
