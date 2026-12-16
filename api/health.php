<?php
declare(strict_types=1);
define('ITJ_APP', true);
require dirname(__DIR__) . '/itj/http.php';
[$db] = startRequest(['GET']);
run($db, 'SELECT 1 FROM itj_products LIMIT 1');
respond(['ok'=>true]);
