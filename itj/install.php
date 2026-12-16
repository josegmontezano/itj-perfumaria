<?php
declare(strict_types=1);
defined('ITJ_APP') || exit;
require_once __DIR__ . '/db.php';

const KEY_PATH = __DIR__ . '/chave.php';
const CONFIG_PATH = __DIR__ . '/config.php';

function installKey(): string
{
    // A chave nunca sai na resposta HTTP. Só o titular da hospedagem lê o arquivo.
    if (!file_exists(KEY_PATH)) {
        $out = fopen(KEY_PATH, 'xb');
        if (!$out) {
            throw new RuntimeException('Não foi possível criar a chave.');
        }
        fwrite($out, "<?php exit; ?>\n" . bin2hex(random_bytes(20)) . "\n");
        fclose($out);
        chmod(KEY_PATH, 0600);
    }
    $lines = file(KEY_PATH, FILE_IGNORE_NEW_LINES);
    if (!isset($lines[1]) || !preg_match('/^[0-9a-f]{40}$/D', $lines[1])) {
        throw new RuntimeException('Chave inválida.');
    }
    return $lines[1];
}
function field(string $key): string
{
    return is_string($_POST[$key] ?? null) ? $_POST[$key] : '';
}

function installStore(string $key): void
{
    if (!sameHost() || !hash_equals($key, trim(field('key')))) {
        throw new InvalidArgumentException('Confira a chave no Gerenciador de Arquivos e abra esta página no endereço HTTPS da loja.');
    }
    $database = trim(field('database'));
    $user = trim(field('user'));
    $dbpass = field('dbpass');
    $email = strtolower(trim(field('email')));
    $password = field('password');
    if (!preg_match('/^[a-z0-9_-]{1,64}$/iD', $database) || !preg_match('/^[a-z0-9_.-]{1,80}$/iD', $user)
        || $dbpass === '' || strlen($dbpass)>512) {
        throw new InvalidArgumentException('Confira o nome do banco, o usuário MySQL e a senha informados no hPanel.');
    }
    if (!filter_var($email, FILTER_VALIDATE_EMAIL) || strlen($email) > 254) {
        throw new InvalidArgumentException('Confira o e-mail da administração.');
    }
    if (mb_strlen($password) < 12 || strlen($password) > 72 || trim($password) === '' ||
        str_contains($password, "\0") || $password === $dbpass || $password === $key) {
        throw new InvalidArgumentException('Crie uma senha própria para o painel com pelo menos 12 caracteres e até 72 bytes.');
    }
    if (!hash_equals($password, field('confirm'))) {
        throw new InvalidArgumentException('As senhas do painel estão diferentes.');
    }
    $config = [
        'host'=>getenv('ITJ_DB_HOST') ?: 'localhost',
        'port'=>(int)(getenv('ITJ_DB_PORT') ?: 3306),
        'user'=>$user, 'password'=>$dbpass, 'database'=>$database,
        'admin_email'=>$email,
        'admin_hash'=>password_hash($password, defined('PASSWORD_ARGON2ID') ? PASSWORD_ARGON2ID : PASSWORD_DEFAULT),
        'key'=>bin2hex(random_bytes(32)),
    ];
    $db = connectStore($config);
    $sql = file_get_contents(__DIR__ . '/instalacao.sql');
    if (!$sql) {
        throw new RuntimeException('Arquivo de instalação indisponível.');
    }
    // Apenas o SQL local da versão. Cada comando termina em ponto e vírgula e quebra de linha.
    foreach (preg_split('/;[ \t]*\r?\n/', $sql) as $statement) {
        if (trim($statement) !== '') {
            $db->exec($statement);
        }
    }
    if ((int)one($db, 'SELECT COUNT(*) n FROM itj_products')['n'] < 33) {
        throw new RuntimeException('Catálogo incompleto.');
    }
    $php = "<?php\ndefined('ITJ_APP') || exit;\nreturn " . var_export($config, true) . ";\n";
    $temp = __DIR__ . '/.instalacao-' . bin2hex(random_bytes(12)) . '.php';
    if (file_put_contents($temp, $php, LOCK_EX) !== strlen($php) || !chmod($temp, 0600)
        || file_exists(CONFIG_PATH) || !rename($temp, CONFIG_PATH)) {
        @unlink($temp);
        throw new RuntimeException('Não foi possível salvar a configuração.');
    }
    @unlink(KEY_PATH);
}
