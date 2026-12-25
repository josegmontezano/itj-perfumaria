# ITJ Perfumaria

[Loja](https://itj-perfumaria.vercel.app/) · [Área administrativa](https://itj-perfumaria.vercel.app/admin) · [Repositório](https://github.com/josegmontezano/itj-perfumaria)

As páginas da loja são montadas no servidor em Python 3.12, com Flask e modelos HTML. Os arquivos de estilo e as fotos estão em `public/`. Os formulários funcionam sem JavaScript e sem instalação pelo cliente. A Vercel hospeda o site e o Neon mantém os dados em PostgreSQL.

## Navegação

| Aba | Endereço | Conteúdo |
| --- | --- | --- |
| Início | `/` | Entrada da loja e atalhos para as coleções |
| Produtos | `/produtos` | Todos os perfumes ativos |
| Lançamentos | `/lancamentos` | Os dez últimos cadastros ativos, por código decrescente |
| Promoções | `/promocoes` | Apenas perfumes ativos com desconto acima de zero |
| Sobre nós | `/sobre` | Apresentação da loja, compra e postagem |
| Contato | `/contato` | Atendimento por assunto no WhatsApp |

A busca do cabeçalho consulta o catálogo completo. Os filtros de cada coleção restringem apenas os itens daquela página. Os links antigos com `?q=`, `?ordem=new` e `?promo=1` redirecionam para as páginas correspondentes. A sacola permanece disponível em todas as abas. Lançamentos segue a ordem de inclusão no catálogo porque o cadastro não tem uma data de lançamento do fabricante.

## Funcionamento

- O catálogo consulta os produtos ativos, permite filtrar por marca, família, disponibilidade e promoção e tem busca sem diferenciação de acentos. O catálogo inicial contém 38 cadastros e 37 ativos, com Rayhaan Obsidian visível e Terra oculto.
- A sacola guarda códigos e quantidades em um cookie de sete dias. O servidor recalcula preços, descontos e disponibilidade antes de abrir o WhatsApp. O pedido depende de confirmação e não gera reserva, baixa de estoque ou lançamento financeiro.
- Para informar estoque a confirmar, deixe a quantidade em branco. Para esgotado, use zero. A vitrine e as fotos ficam em escala de cinza enquanto a quantidade for zero. Uma quantidade positiva devolve automaticamente as cores originais. O painel registra as alterações nas quantidades e no financeiro pelo histórico do PostgreSQL. Se duas pessoas editarem a mesma versão, a segunda deve recarregar os dados.
- O endereço antigo `/admin.html` leva a `/admin`. As páginas de estoque, financeiro e estatísticas, inclusive o CSV, exigem uma sessão válida. O login usa scrypt, expira em oito horas e limita as tentativas por origem. As requisições que modificam dados precisam vir da própria página em HTTPS.
- Os links externos das fichas permitem consultar as referências fornecidas para cada fragrância. A disponibilidade das páginas dos fabricantes pode mudar.

## Fragrâncias Tharawat

Os registros 34 a 38 usam os preços, as condições de pagamento e as artes da ITJ. A vitrine enquadra cada frasco em CSS e mantém o arquivo original. A fotografia dos produtos anteriores continua inalterada. A quantidade fica em branco até a loja informar o estoque.

Referências para os nomes e as notas olfativas

- [Eish Bikuli Fakhr](https://www.kosmetic.com.br/tharawat---eish-bikuli-fakhr/p)
- [Risalat Min Alaliha](https://www.tharawat.com.br/produtos/perfumearabe-risalat-min-alaliha/)
- [Alkuhul Alnabil](https://www.tharawat.com.br/produtos/perfumearabe-alkuhul-alnabil/)
- [Fawz Alnaadi](https://www.tharawat.com.br/produtos/fawz-alnaadi-esy7w/)
- [Qahwat Kanila](https://www.tharawat.com.br/produtos/qahwat-kanila-1jx4v/). A pirâmide segue a ficha da marca, que difere da arte de divulgação da loja.

## Identidade visual

O banner usa uma composição arquitetônica original em WebP, com uma versão panorâmica e uma versão preparada para telas estreitas. As fotos de fundo mantêm suas proporções com `object-fit: cover`; as antigas imagens laterais repetidas deixam de ser usadas. A navegação, o banner, as coleções e os benefícios usam a mesma largura e margens responsivas. As fotos dos perfumes continuam as mesmas.

## Implantação na Vercel

Use a raiz do repositório, com `app.py` e `vercel.json`. A configuração seleciona Flask e a versão do Python está em `.python-version`. Mantenha os comandos de compilação, instalação e a pasta de saída nos padrões do framework. A Vercel instala `requirements.txt` e atende os arquivos de `public/` pela CDN.

No projeto da Vercel, configure as variáveis abaixo de forma privada. A instalação atual reutiliza as variáveis do projeto ITJ. Nunca copie os valores para o Git, o ZIP ou o código da página.

| Variável | Uso |
| --- | --- |
| `DATABASE_URL` | Conexão PostgreSQL do Neon. Prefira o endereço com pool. A conexão verifica o certificado TLS e o nome do servidor. |
| `ITJ_ADMIN_EMAIL` | E-mail de acesso à administração em produção. |
| `ITJ_ADMIN_PASSWORD_HASH` | Valor scrypt existente ou gerado em terminal privado com `python gerar_senha.py`. Marque a variável como sensível. |
| `ITJ_DOMAINS` | Opcional. Outros domínios próprios separados por vírgula, sem protocolo e sem caminhos. Cadastre-os também na Vercel. |

A implantação usa o código do GitHub. Para futuras publicações, confira a revisão selecionada em Deployments e a integração em Settings → Git. Faça uma prévia antes de publicar. O login de produção fica fora das prévias. Alterações em variáveis exigem nova implantação.

## Banco PostgreSQL

A instalação atual usa as sete tabelas e os três gatilhos já presentes no Neon. **Não rode os SQLs no banco existente.** Para criar um banco vazio em outro ambiente, use primeiro `db/esquema.sql` e depois `db/catalogo.sql`. Os arquivos incluem a estrutura e a cópia inicial dos produtos. O histórico privado permanece no Neon. A tabela de acessos antiga pode conter uma coluna extra que esta versão ignora.

Antes de publicar, confira se `/api/health` retorna sucesso e se `/api/stock` contém os produtos esperados. Teste o redirecionamento HTTP para HTTPS e o login em `/admin`. Preserve as cópias de segurança do banco separadamente.

## Estatísticas e privacidade

O painel conta acessos às seis páginas da vitrine mediante autorização. Mudar de página registra outro acesso e mantém a identificação do visitante e da sessão dentro do prazo de validade dos cookies. A primeira quinzena vai do dia 1 ao 15 e a segunda vai do dia 16 ao fim do mês. Dia, mês, ano, picos e exportação CSV usam o horário de Brasília. Os períodos contam identificadores únicos, sem somar totais diários. Cada navegador pode gerar um identificador. Uma sessão expira após 30 minutos de inatividade.

O município, estado e país são estimados a partir dos cabeçalhos geográficos da Vercel. O registro estatístico não salva IP completo, endereço, bairro ou coordenadas. A limpeza durante o uso remove eventos com mais de 25 meses. A opção de privacidade no rodapé apaga os acessos vinculados ao identificador do cookie atual quando a autorização é retirada.

As preferências e sacolas da versão anterior ficavam no armazenamento local do navegador. A versão Python usa cookies seguros e solicita nova autorização. O histórico já agregado no Neon continua disponível. Prévias, buscas e filtros não alimentam os totais.

## Testes locais

Crie um ambiente virtual Python 3.12, instale `requirements.txt` e `pytest`. Execute `python -m pytest -q`. Os testes de integração exigem um PostgreSQL local temporário chamado `itj_test` em `127.0.0.1`, inicializado pelos dois arquivos SQL. Defina `DATABASE_URL` apenas para essa cópia e `ITJ_LOCAL_TEST=1`. A suíte grava lançamentos e estoque fictícios nessa cópia, que deve estar vazia antes de cada preparação. Use um servidor local com certificado de teste para abrir a loja por HTTPS.
