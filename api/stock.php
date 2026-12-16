<?php
declare(strict_types=1);
define('ITJ_APP', true);
require dirname(__DIR__) . '/itj/http.php';
[$db] = startRequest(['GET']);
respond(many($db, 'SELECT id,name,brand,price_cents,discount,discount_scope,family,notes,stock,image_path,description,source_url
    FROM itj_products WHERE active=1 ORDER BY id'));
