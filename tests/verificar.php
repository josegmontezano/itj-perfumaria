<?php
declare(strict_types=1);
if (PHP_SAPI !== 'cli') {
    http_response_code(404);
    exit;
}
define('ITJ_APP', true);
$root = dirname(__DIR__);
require "$root/itj/time.php";
require "$root/itj/geo.php";

function verify(bool $result, string $label): void
{
    if (!$result) {
        throw new RuntimeException($label);
    }
}

foreach ([
    ['2026-12-31', 'day', '2026-12-31', '2027-01-01'],
    ['2026-12-15', 'half', '2026-12-01', '2026-12-16'],
    ['2028-02-16', 'half', '2028-02-16', '2028-03-01'],
    ['2026-12-16', 'month', '2026-12-01', '2027-01-01'],
    ['2026-12-16', 'year', '2026-01-01', '2027-01-01'],
] as [$date, $period, $start, $end]) {
    verify(periodDates($date, $period) === [$start, $end], "Período inválido para $date");
}
foreach (['index.html', 'admin.html', 'instalar.php', 'itj/instalacao.sql', 'itj/.htaccess', '.htaccess'] as $path) {
    verify(is_file("$root/$path"), "Falta $path");
}
for ($i = 1; $i <= 33; ++$i) {
    $image = "$root/images/catalogue/$i.webp";
    verify(is_file($image) && substr(file_get_contents($image, false, null, 0, 12), 8) === 'WEBP', "Imagem $i");
}
foreach (['stock','admin','login','finance','visit','analytics','geo','health'] as $route) {
    verify(is_file("$root/api/$route.php"), "Rota $route");
}
foreach (glob("$root/*.{js,css,html}", GLOB_BRACE) as $file) {
    $contents = file_get_contents($file);
    verify(!preg_match('/vercel[.]app|neon[.]tech|neon[.]build/i', $contents), "Serviço de origem em $file");
}
if (file_exists(GEO_DATABASE)) {
    verify(geoReady(), 'Base de cidades incompatível');
    verify(locationFor('127.0.0.1') === ['', '', ''], 'Localização inválida para endereço local');
}
echo "OK. Períodos, imagens, rotas e arquivos da loja conferidos.\n";
