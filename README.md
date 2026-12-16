# ITJ Perfumaria

Vitrine com sacola e confirmação pelo WhatsApp, catálogo, controle de estoque, financeiro e painel de acessos. Aplicação PHP com banco MySQL/MariaDB na própria hospedagem. As fotos e a interface acompanham o projeto. A instalação e a operação dispensam Vercel, Neon, Node.js e etapas de compilação.

## Publicação na Hostinger

1. Use uma hospedagem com PHP 8.2 ou superior, PDO MySQL, mbstring, HTTPS e suporte a .htaccess. Valide primeiro em um domínio temporário ou subdomínio vazio. Se já houver conteúdo, faça uma cópia de segurança antes de alterá-lo.
2. No hPanel, escolha o site, abra **Bancos de dados → Gerenciamento** e crie um banco MySQL vazio e um usuário. Guarde o nome completo do banco e do usuário, com o prefixo da conta, e a senha do banco.
3. Em **Arquivos → Gerenciador de Arquivos**, abra a pasta **public_html** do domínio. Envie e extraia o ZIP da loja. Os arquivos **index.html**, **admin.html**, **instalar.php**, **.htaccess** e as pastas **api**, **itj** e **images** devem estar diretamente em **public_html**. Se usou o ZIP do GitHub, mova o conteúdo da pasta interna para a raiz, inclusive os arquivos ocultos. Remova o ZIP do servidor depois de extrair. A loja usa caminhos relativos à raiz do domínio.
4. Abra **https://seu-dominio/instalar.php**, substituindo o domínio pelo seu. O primeiro acesso gera uma chave. No Gerenciador de Arquivos, clique em **Editar** em **public_html/itj/chave.php**. Copie somente a segunda linha e cole no formulário. Não abra o arquivo da chave no navegador.
5. Preencha os dados MySQL, seu e-mail administrativo e uma senha nova de pelo menos 12 caracteres. Clique em **Instalar a loja**. O instalador cria sete tabelas e cadastra os 33 produtos. O banco usa localhost e a porta 3306 por padrão. O instalador se bloqueia ao gravar a configuração e elimina a chave temporária.
6. Entre em **/admin.html** e confira a loja em **/**. O diagnóstico **/api/health.php** deve retornar um objeto com ok igual a true. Ative o redirecionamento para HTTPS no domínio. Evite cache nas rotas **/api/** e **/instalar.php**.

O arquivo **itj/instalacao.sql** já é executado pelo instalador. Ele contém o esquema e catálogo inicial. Não há necessidade de importá-lo manualmente. Os cadastros existentes são preservados em caso de reexecução. O catálogo da versão de 16/12/2026 tem 32 itens visíveis, entre eles Rayhaan Obsidian. Terra está oculto. Quantidades em branco indicam estoque a confirmar. O valor zero indica esgotado.

## Histórico e passagem para o novo domínio

O Git não contém registros de acesso, e-mails de administração, senhas, chaves ou sessões. Para preservar o histórico fornecido separadamente, abra **phpMyAdmin → banco da ITJ → Importar**, escolha o SQL privado de acessos e execute após instalar a loja. Mantenha esse arquivo fora de public_html e do Git. O identificador de cada evento impede duplicação na reimportação. Os códigos históricos de visitante e sessão foram transformados para manter as contagens dentro desse conjunto. Um navegador que visitar o novo domínio poderá receber outro identificador.

A cópia de dados é pontual. No momento da extração não havia lançamentos financeiros nem movimentações de estoque. Não existe sincronização com a instalação anterior. Antes da troca definitiva, confira alterações de preço, estoque, lançamentos e visitas ocorridas depois da cópia. Quando possível, suspenda edições enquanto conclui a mudança.

Teste a busca por Obsidian, a sacola com Pix e cartão, o atendimento por WhatsApp, o login, as fotos, a autorização e retirada de estatísticas, o histórico e o CSV. Teste gravações em uma base isolada. Confira o HTTPS e os resultados no domínio novo antes de desligar a instalação anterior. As vendas são confirmadas no WhatsApp. O pedido não gera baixa automática nem reserva de estoque.

## Estatísticas sem coleta de bairro

Os totais incluem apenas acessos autorizados. Visitantes são navegadores estimados. Uma sessão recomeça após 30 minutos sem registro. A quinzena civil vai de 1 a 15 ou de 16 ao fim do mês. Os períodos e horários usam America/Sao_Paulo. O sistema faz a limpeza de eventos com mais de 25 meses durante o uso. A tabela de acessos não contém IP completo, GPS ou endereço.

- O ZIP completo para a Hostinger já contém a base de cidades em **itj/city.mmdb**. Após extraí-lo, a localização é consultada no servidor da loja.
- No GitHub, o arquivo de dados de 120 MB é instalado à parte. No painel, entre em **Estatísticas de acesso → Instalar base local DB-IP**. Essa ação opcional usa cURL e zlib para baixar uma versão com checksum verificado. A conexão é feita pelo servidor sem enviar dados de visitantes. Em caso de indisponibilidade, baixe a versão MMDB de [DB-IP City Lite](https://db-ip.com/db/download/ip-to-city-lite), extraia o arquivo e envie-o para **itj/city.mmdb**. Use o mesmo procedimento para atualizações.
- Sem o arquivo, visitas e horários continuam funcionando, com localização não informada. A estimativa de município, região e país depende da cobertura e de o servidor fornecer o IP de origem correto em REMOTE_ADDR. Se usar um proxy ou CDN, configure a restauração do IP real na hospedagem.
- [Geolocalização por DB-IP](https://db-ip.com/) · [Créditos e licenças](itj/CREDITOS.md).

## Segurança e manutenção

- Verifique que **/itj/config.php**, **/itj/instalacao.sql** e **/itj/city.mmdb** não são acessíveis pela web. O servidor deve negar o acesso a toda a pasta itj. Em Apache/LiteSpeed, preserve os arquivos .htaccess. Se usar Nginx no VPS, configure o bloqueio de /itj/, /tests/ e arquivos ocultos, além do PHP-FPM e HTTPS, antes de instalar. O JavaScript chama os endpoints .php diretamente.
- O diretório itj precisa de permissão de escrita pelo PHP durante a instalação. Não use permissões públicas de escrita. O arquivo de configuração gerado contém segredos locais. Preserve-o em atualizações, junto com a base de cidades, e mantenha cópias privadas do banco e da configuração.
- Para ambientes com banco em outro servidor, as variáveis opcionais ITJ_DB_HOST e ITJ_DB_PORT configuram o instalador. ITJ_HTTPS_PROXY deve ficar desativada, salvo quando um proxy confiável substitui o cabeçalho X-Forwarded-Proto e é o único caminho para o servidor.
- O instalador cria uma conta administrativa. A senha é guardada como hash. O cookie de sessão é seguro, HttpOnly e SameSite Strict, com duração de oito horas. O acesso bloqueia tentativas excessivas por 15 minutos.
- Para checar arquivos e limites de período em terminal, execute `php tests/verificar.php`. Esse teste não grava dados no banco.

## Ajuda da Hostinger

[Criação de banco MySQL](https://www.hostinger.com/br/support/1583542-como-criar-um-novo-banco-de-dados-mysql-na-hostinger/) · [Gerenciador de arquivos](https://www.hostinger.com/br/support/4548688-como-usar-o-gerenciador-de-arquivos-na-hostinger/) · [Importação pelo phpMyAdmin](https://www.hostinger.com/br/support/1884149-como-importar-um-banco-de-dados-com-o-phpmyadmin-no-hostinger/)
