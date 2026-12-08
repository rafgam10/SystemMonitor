# Banco de dados e migrações

O SystemMonitor utiliza SQLAlchemy para persistência e Alembic para controlar a estrutura do banco.
A configuração inicial utiliza SQLite, sem necessidade de servidor ou driver adicional.

O monitor grava uma amostra a cada 5 segundos e persiste as mudanças de estado dos alertas.
Consulte o [guia de uso](monitor.md) para executar e consultar o histórico.

## Configuração

`src/core/config.py` define a URL usada tanto pela aplicação quanto pelo Alembic.
Por padrão, o arquivo fica em `data/systemmonitor.db`, com caminho absoluto calculado a partir do projeto.
Não importa qual seja a pasta atual do terminal.

Para usar outro arquivo, defina a variável de ambiente antes de iniciar o processo:

```bash
export DATABASE_URL="sqlite:///data/outro-banco.db"
```

Caminhos SQLite relativos também são resolvidos a partir da raiz do projeto.
O diretório que receberá o banco deve existir.
Um arquivo `.env` não é carregado automaticamente.

Não duplique a URL em `alembic.ini` e não versione bancos locais ou credenciais.
A pasta `data/` é mantida por `.gitkeep`; o banco e seus arquivos auxiliares são ignorados pelo Git.
Um eventual `app.db` antigo não é movido, apagado ou migrado automaticamente.

## Criar ou atualizar o banco

Na raiz do repositório, com as dependências de `requirements.txt` disponíveis no ambiente existente:

```bash
python -m alembic upgrade head
```

Esse comando cria ou atualiza o banco e registra sua versão.
Importar os módulos Python não cria o arquivo nem executa `create_all()`.
O monitor não aplica migrações automaticamente: se o banco estiver ausente ou desatualizado,
a coleta continua, mas a interface mostra que o histórico está indisponível.

Para consultar o estado e conferir se os modelos correspondem ao banco:

```bash
python -m alembic current
python -m alembic check
```

De outra pasta, informe o caminho de `alembic.ini` com a opção `-c`.
Os caminhos dos scripts e das importações são calculados a partir desse arquivo.

## Métricas e alertas

`src/storage/models.py` registra a tabela `system_metrics`:

| Coluna | Conteúdo |
| --- | --- |
| `id` | Identificador inteiro e chave primária. |
| `recorded_at` | Data e horário da coleta em UTC. |
| `cpu_percent` | Percentual de utilização da CPU, entre 0 e 100. |
| `memory_percent` | Percentual de utilização da memória, entre 0 e 100. |
| `disk_percent` | Espaço ocupado no sistema de arquivos `/`, entre 0 e 100; pode ser nulo. |
| `network_received_bps` | Taxa recebida, em **bytes por segundo**, não bits; pode ser nula. |
| `network_sent_bps` | Taxa enviada, em **bytes por segundo**, não bits; pode ser nula. |
| `network_interface` | Nome da interface medida, ou nulo se não houver uma disponível. |

O SQLite armazena `recorded_at` sem informação de fuso horário.
O valor padrão gerado pelo modelo é UTC; ao informar o campo manualmente, forneça também UTC sem offset.
O horário possui um índice para facilitar consultas de histórico.

A primeira migração está em `migrations/versions/0001_create_system_metrics.py`.
Ela cria a tabela, o índice e as restrições de percentual.

A migração `0002_add_history_and_alerts.py` acrescenta disco e rede sem apagar os registros existentes.
Nas amostras antigas, as colunas novas ficam nulas: não há valores inventados para períodos anteriores.
Uma taxa de rede ainda não calculada também fica nula; zero representa uma medição real sem tráfego.

A tabela `system_alerts` guarda transições, e não uma linha por atualização da tela:

| Coluna | Conteúdo |
| --- | --- |
| `id` | Identificador estável para evitar duplicação em novas tentativas de gravação. |
| `recorded_at` | Horário UTC da transição confirmada. |
| `component` | `cpu`, `ram` ou `disk`. |
| `level` | `warning`, `critical` ou `normal` para recuperação. |
| `previous_level` | Estado anterior do componente. |
| `value` | Percentual medido na confirmação. |
| `threshold` | Limite de entrada ou recuperação que provocou a mudança. |

As amostras e os alertas de um lote são gravados na mesma transação.
O histórico não possui exclusão automática. O arquivo `src/storage/modal.py` não faz parte
desses novos modelos nem é alterado por essa migração.

## Alterar os modelos

1. Aplique as migrações existentes no banco de desenvolvimento.
2. Altere ou adicione modelos herdando de `Base`.
3. Se criar outro módulo de modelos, importe-o em `migrations/env.py`.
4. Gere uma proposta de migração:

   ```bash
   python -m alembic revision --autogenerate -m "descrever alteracao"
   ```

5. Revise o arquivo gerado, especialmente alterações que podem apagar dados.
6. Aplique a migração e confira o resultado com `alembic check`.

As migrações do SQLite usam o modo batch para permitir alterações que exigem recriar tabelas.
Não substitua o fluxo de migrações por `Base.metadata.create_all()`.
Faça backup antes de migrar bancos com dados importantes.
O downgrade da migração inicial remove a tabela e seu histórico.
O downgrade de `0002` para `0001` preserva CPU e RAM, mas remove disco, rede e a tabela de alertas.

## Testes

Os testes utilizam `unittest`, incluído no Python:

```bash
python -m unittest discover -s tests -v
```

São utilizados bancos temporários, sem modificar o banco padrão.
A suíte verifica importações sem efeitos no banco, resolução de caminhos, geração offline de SQL,
upgrade preservando dados, downgrade, correspondência entre modelo e migração, gravação,
limites dos percentuais, consultas por período e exportação.
Nenhum novo ambiente virtual é necessário.
