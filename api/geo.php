<?php
declare(strict_types=1);
define('ITJ_APP', true);
require dirname(__DIR__) . '/itj/http.php';
require dirname(__DIR__) . '/itj/geo.php';
startRequest(['POST'], true);

// Opcional na cópia do Git. O ZIP de instalação já contém este arquivo.
// Sem parâmetros de rede vindos do cliente e sem dados de visitantes.
if (geoReady()) {
    respond(['ok'=>true]);
}
if (!function_exists('curl_init') || !function_exists('gzopen')) {
    fail(503, 'Habilite cURL e zlib ou instale manualmente o arquivo itj/city.mmdb.');
}
$lock = fopen(dirname(GEO_DATABASE) . '/geo.lock', 'c');
if (!$lock || !flock($lock, LOCK_EX | LOCK_NB)) {
    fail(409, 'Uma instalação da base já está em andamento.');
}
@set_time_limit(180);
$compressed = GEO_DATABASE . '.gz.tmp';
$unpacked = GEO_DATABASE . '.tmp';
try {
    $dest = fopen($compressed, 'wb');
    if (!$dest) {
        throw new RuntimeException();
    }
    $curl = curl_init('https://download.db-ip.com/free/dbip-city-lite-2026-12.mmdb.gz');
    curl_setopt_array($curl, [
        CURLOPT_FILE=>$dest, CURLOPT_FAILONERROR=>true, CURLOPT_CONNECTTIMEOUT=>10,
        CURLOPT_TIMEOUT=>125, CURLOPT_FOLLOWLOCATION=>false, CURLOPT_MAXFILESIZE=>65000000,
        CURLOPT_SSL_VERIFYPEER=>true, CURLOPT_SSL_VERIFYHOST=>2,
    ]);
    $downloaded = curl_exec($curl);
    fclose($dest);
    if (!$downloaded || hash_file('sha256', $compressed) !== '9d04994aff5295a26485012de9ef78510b62d2855f23b770f6934235afc12ae4') {
        throw new RuntimeException();
    }
    $in = gzopen($compressed, 'rb');
    $out = fopen($unpacked, 'wb');
    if (!$in || !$out) {
        throw new RuntimeException();
    }
    while (!gzeof($in)) {
        $chunk = gzread($in, 524288);
        if ($chunk === false || fwrite($out, $chunk) !== strlen($chunk)) {
            throw new RuntimeException();
        }
    }
    gzclose($in);
    fclose($out);
    if (hash_file('sha256', $unpacked) !== 'dc396b232a99182db699de768ac8348556b8c6a4c7c5b2bd50620c521560a9dd') {
        throw new RuntimeException();
    }
    readGeoDatabase($unpacked)->close();
    if (!rename($unpacked, GEO_DATABASE)) {
        throw new RuntimeException();
    }
} catch (Throwable $e) {
    fail(503, 'Não foi possível instalar a base. Baixe o arquivo MMDB de cidades no site DB-IP e envie-o descompactado como itj/city.mmdb.');
} finally {
    @unlink($compressed);
    @unlink($unpacked);
    flock($lock, LOCK_UN);
    fclose($lock);
}
respond(['ok'=>true]);
