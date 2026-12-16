<?php
declare(strict_types=1);
define('ITJ_APP', true);
ini_set('display_errors', '0');
header('Referrer-Policy: no-referrer');
umask(0077);
header('Content-Type: text/html; charset=utf-8');
header('Cache-Control: no-store');
header('X-Robots-Tag: noindex, nofollow');
header('X-Frame-Options: DENY');
header("Content-Security-Policy: default-src 'self'; style-src 'self' 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'");
require __DIR__ . '/itj/install.php';
require __DIR__ . '/itj/geo.php';
$ready = false;
$showForm = false;
$message = '';
$lock = null;
try {
    if (!httpsRequest()) {
        http_response_code(403);
        $message = 'Abra o endereço da loja com HTTPS para instalar.';
    } elseif (file_exists(CONFIG_PATH)) {
        $ready = true;
        if ($_SERVER['REQUEST_METHOD'] === 'POST') {
            http_response_code(409);
        }
    } elseif (PHP_VERSION_ID < 80200 || !extension_loaded('mbstring') || !extension_loaded('pdo_mysql')) {
        $message = 'Selecione PHP 8.2 ou mais recente e habilite pdo_mysql e mbstring no hPanel.';
    } elseif (!is_writable(__DIR__ . '/itj')) {
        $message = 'O PHP precisa conseguir gravar na pasta itj. Verifique o proprietário e as permissões no hPanel.';
    } else {
        $lock = fopen(__DIR__ . '/itj/setup.lock', 'c');
        if (!$lock || !flock($lock, LOCK_EX)) {
            throw new RuntimeException('Falha ao bloquear instalador.');
        }
        clearstatcache();
        if (file_exists(CONFIG_PATH)) {
            $ready = true;
        } else {
            $key = installKey();
            $showForm = true;
            if ($_SERVER['REQUEST_METHOD'] === 'POST') {
                installStore($key);
                $ready = true;
                $showForm = false;
            }
        }
    }
} catch (InvalidArgumentException $e) {
    http_response_code(400);
    $message = $e->getMessage();
} catch (PDOException $e) {
    http_response_code(422);
    $message = 'Não foi possível preparar o banco. Confira se ele já existe no hPanel, os prefixos do nome e do usuário, a senha e as permissões.';
    error_log('ITJ banco ' . $e->getCode() . ' linha ' . $e->getLine());
} catch (Throwable $e) {
    http_response_code(500);
    $message = 'Confira a gravação na pasta itj e a presença de instalacao.sql. Consulte o registro de erros da hospedagem.';
    error_log('ITJ instalação ' . get_class($e) . ' linha ' . $e->getLine());
} finally {
    if (is_resource($lock)) {
        flock($lock, LOCK_UN);
        fclose($lock);
    }
}
?>
<!doctype html>
<html lang="pt-BR">
<head>
  <meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Instalação | ITJ Perfumaria</title>
  <link rel="icon" href="/images/itj-logo.jpg"><link rel="stylesheet" href="/style.css">
  <style>
    .setup{max-width:700px;margin:clamp(18px,6vh,74px) auto;padding:0 20px 32px}
    .setup .logo{width:fit-content}.setup .logo img{width:64px;height:64px}
    .setup h1{font:normal clamp(30px,5vw,42px)/1.12 Georgia,serif;color:var(--cream);margin:28px 0 14px}
    .setup h2{font:normal 23px Georgia,serif;margin:0 0 12px;color:var(--gold)}
    .setup code,.setup a{color:var(--cream)}.setup a.btn{color:#15100b}.setup label{display:grid;gap:5px;margin:14px 0 0}
    .setup input{width:100%;font-size:16px}.setup .adminpanel{margin:16px 0;padding:20px}.setup p{margin:8px 0 16px}
    .alert{color:var(--red);border-left:3px solid var(--red);padding-left:12px}
    .setup .split{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(235px,100%),1fr));gap:0 16px}
  </style>
</head>
<body>
<main class="setup">
  <div class="logo"><img src="/images/itj-logo.jpg" alt=""><strong>ITJ Perfumaria</strong></div>
  <?php if ($ready): ?>
    <h1>Loja configurada</h1>
    <p>O instalador está bloqueado. Entre no painel com o e-mail e a senha escolhidos na instalação.</p>
    <?php if (!geoReady()): ?><p class="muted">Para estimar a localização de novos acessos, instale a base de cidades na aba de estatísticas.</p><?php endif ?>
    <div class="actions"><a class="btn" href="/admin.html">Abrir painel</a><a class="secondary" href="/">Ver loja</a></div>
  <?php else: ?>
    <h1>Configurar a loja</h1>
    <?php if ($message !== ''): ?><p role="alert" class="alert"><?=htmlspecialchars($message, ENT_QUOTES, 'UTF-8')?></p><?php endif ?>
    <?php if ($showForm): ?>
    <form method="post" action="/instalar.php" autocomplete="off">
      <section class="adminpanel">
        <h2>Confirmar acesso à hospedagem</h2>
        <p class="muted">No Gerenciador de Arquivos, abra <code>public_html/itj/chave.php</code> em <strong>Editar</strong>. Copie apenas o código da segunda linha. Ele é válido para uma instalação.</p>
        <label>Chave de instalação<input type="password" name="key" required autocomplete="off" maxlength="60"></label>
      </section>
      <section class="adminpanel">
        <h2>Banco da Hostinger</h2>
        <p class="muted">Crie um banco MySQL vazio no hPanel. Copie os nomes completos, com o prefixo da conta. As tabelas e os perfumes serão importados automaticamente.</p>
        <div class="split"><label>Nome do banco<input name="database" required maxlength="64" placeholder="u123456789_itj" autocapitalize="off" spellcheck="false"></label>
        <label>Usuário MySQL<input name="user" required maxlength="80" autocapitalize="off" spellcheck="false"></label></div>
        <label>Senha do banco<input type="password" name="dbpass" autocomplete="off" required maxlength="512"></label>
      </section>
      <section class="adminpanel">
        <h2>Acesso administrativo</h2>
        <label>E-mail de acesso<input type="email" name="email" required maxlength="254"></label>
        <div class="split"><label>Nova senha do painel<input type="password" name="password" autocomplete="new-password" minlength="12" maxlength="72" required></label>
        <label>Repita a nova senha<input type="password" name="confirm" autocomplete="new-password" minlength="12" maxlength="72" required></label></div>
        <p class="muted">Use pelo menos 12 caracteres e uma senha diferente da usada no banco.</p>
      </section>
      <button class="btn" type="submit">Instalar a loja</button>
    </form>
    <?php endif ?>
  <?php endif ?>
</main>
</body>
</html>
