// Conteúdo escrito à mão da referência: API C# do VITA e natives identificadas.
// Textos sempre em [português, inglês, russo]. Nada aqui pode ser deduzido só do nome:
// toda identificação precisa de evidência em docs/ (ver o campo doc).
window.VITA_INFO = {
  // ev: live = executado no jogo a partir do C#; server = só servidor, coberto por teste;
  //     part = executado só em parte; none = nunca executado; sim = testado de ponta a ponta com motor falso, não no jogo.
  api: [
    { ns: "GameScript", items: [
      ["OnStartAsync()", "Task", "server", ["O host iniciou. Os eventos esperam este método terminar.", "The host started. Events wait for this method to finish.", "Хост запущен. События ждут завершения этого метода."]],
      ["OnStopAsync()", "Task", "server", ["Encerramento normal; prazo de 1 segundo.", "Normal shutdown; 1-second deadline.", "Обычное завершение; срок 1 секунда."]],
      ["OnPreJoinAsync(JoinRequest request)", "ValueTask<JoinDecision>", "server", ["Decide a entrada antes da reserva; prazo de 2 segundos.", "Decides the join before the reservation; 2-second deadline.", "Решает вопрос о входе до резервирования; срок 2 секунды."]],
      ["OnPlayerJoinedAsync(Player player)", "Task", "server", ["Entrada confirmada.", "Join confirmed.", "Вход подтверждён."]],
      ["OnPlayerLeftAsync(Player player, string reason)", "Task", "server", ["O jogador saiu.", "The player left.", "Игрок вышел."]],
      ["OnRespawnAsync(Player player, long sequence, uint spawnEpoch)", "Task", "server", ["Respawn confirmado pelo servidor.", "Respawn confirmed by the server.", "Возрождение подтверждено сервером."]],
      ["OnPoseViolationAsync(Player player, PoseViolation violation)", "Task", "server", ["Pose implausível; depende de VITA_POSE_POLICY.", "Implausible pose; depends on VITA_POSE_POLICY.", "Неправдоподобная позиция; зависит от VITA_POSE_POLICY."]],
      ["OnCapabilitiesAsync(Player player)", "Task", "server", ["O cliente anunciou ou alterou suas operações.", "The client announced or changed its operations.", "Клиент объявил или изменил свои операции."]],
      ["OnUiEventAsync(Player player, UiEvent e)", "Task", "sim", ["Evento de uma tela aberta: clique, envio ou fechamento. O valor vem do computador do jogador: valide.", "Event from an open screen: click, submit or close. The value comes from the player's computer: validate it.", "Событие открытого экрана: щелчок, отправка или закрытие. Значение приходит с компьютера игрока: проверяйте его."]]
    ] },
    { ns: "Server", items: [
      ["Players", "IReadOnlyCollection<Player>", "server", ["Jogadores ativos conhecidos pelo host.", "Active players known to the host.", "Активные игроки, известные хосту."]],
      ["Find(string playerId)", "Player?", "server", ["Jogador pelo identificador, ou null.", "Player by identifier, or null.", "Игрок по идентификатору или null."]],
      ["InRoom(string room)", "IEnumerable<Player>", "server", ["Jogadores de uma sala.", "Players in a room.", "Игроки комнаты."]],
      ["BroadcastAsync(string room, string text)", "Task", "server", ["Mensagem à sala; ignora falhas individuais de entrega.", "Message to the room; ignores individual delivery failures.", "Сообщение комнате; отдельные ошибки доставки игнорируются."]],
      ["Log(string text)", "void", "server", ["Linha no log do servidor, até 1.000 caracteres.", "Line in the server log, up to 1,000 characters.", "Строка в логе сервера, до 1000 символов."]],
      ["Every(TimeSpan period, Func<Task> callback)", "IDisposable", "server", ["Timer repetido; mínimo de 10 ms.", "Repeating timer; 10 ms minimum.", "Повторяющийся таймер; минимум 10 мс."]],
      ["After(TimeSpan delay, Func<Task> callback)", "IDisposable", "server", ["Timer único; mínimo de 10 ms.", "One-shot timer; 10 ms minimum.", "Однократный таймер; минимум 10 мс."]],
      ["Storage(string scope)", "StorageApi", "server", ["Armazenamento do escopo.", "Storage for the scope.", "Хранилище указанной области."]],
      ["IsStorageDurable", "bool", "server", ["Verdadeiro apenas com PostgreSQL.", "True only with PostgreSQL.", "Истинно только с PostgreSQL."]]
    ] },
    { ns: "Storage", items: [
      ["GetAsync<T>(string key)", "Task<StoredValue<T>?>", "server", ["Valor e revisão, ou null.", "Value and revision, or null.", "Значение и ревизия или null."]],
      ["PutAsync<T>(string key, T value, long revision)", "Task<long?>", "server", ["Grava se a revisão conferir; 0 só cria; null indica conflito.", "Writes if the revision matches; 0 only creates; null means conflict.", "Записывает, если ревизия совпадает; 0 только создаёт; null — конфликт."]]
    ] },
    { ns: "Player", items: [
      ["Pose", "Pose?", "server", ["Última pose aceita, a 5 Hz; informada pelo cliente.", "Last accepted pose, at 5 Hz; reported by the client.", "Последняя принятая позиция, 5 раз в секунду; сообщает клиент."]],
      ["Supports(string operation)", "bool", "server", ["O cliente anunciou a operação.", "The client announced the operation.", "Клиент объявил операцию."]],
      ["SendMessageAsync(string text)", "Task", "server", ["Mensagem a clientes v6 ou v7; 1 a 256 bytes UTF-8.", "Message to v6 or v7 clients; 1 to 256 UTF-8 bytes.", "Сообщение клиентам v6 или v7; 1–256 байт UTF-8."]],
      ["KickAsync()", "Task", "server", ["Encerra a sessão.", "Ends the session.", "Завершает сессию."]],
      ["CommandAsync(string op, object? args = null)", "Task<JsonElement>", "server", ["Envia uma operação pelo nome.", "Sends an operation by name.", "Отправляет операцию по имени."]],
      ["TeleportAsync(Pose to)", "Task", "live", ["Teleporta o jogador. Longe, leva cerca de 25 s.", "Teleports the player. Far away, it takes about 25 s.", "Телепортирует игрока. Далеко — около 25 с."], "player.teleport"],
      ["GetStateAsync()", "Task<PlayerGameState>", "live", ["Pose e vida.", "Pose and health.", "Позиция и здоровье."], "player.state"],
      ["SetHealthAsync(int health)", "Task", "live", ["Define a vida, 0 a 100.000. Vida 0 exige --allow-unverified.", "Sets health, 0 to 100,000. Health 0 requires --allow-unverified.", "Задаёт здоровье, 0–100 000. Для 0 нужен --allow-unverified."], "player.set_health"],
      ["DamageAsync(int amount)", "Task", "live", ["Aplica dano, 1 a 100.000. Dano letal exige --allow-unverified.", "Applies damage, 1 to 100,000. Lethal damage requires --allow-unverified.", "Наносит урон, 1–100 000. Для смертельного нужен --allow-unverified."], "player.damage"],
      ["GetMissionsAsync()", "Task<MissionState>", "live", ["Hashes de conteúdo e telemetria ativos; somente leitura.", "Active content and telemetry hashes; read-only.", "Хеши активного контента и телеметрии; только чтение."], "mission.state"],
      ["CreateNpcAsync(Pose at, uint? model = null)", "Task<Npc>", "live", ["Cria um NPC só no jogo deste jogador, com o modelo do próprio jogador.", "Creates an NPC only in this player's game, with the player's own model.", "Создаёт NPC только в игре этого игрока, с его собственной моделью."], "npc.create"],
      ["CreateVehicleAsync(ulong modelHash, Pose at)", "Task<Vehicle>", "live", ["Cria um veículo; o modelo precisa já existir perto do jogador.", "Creates a vehicle; the model must already exist near the player.", "Создаёт транспорт; модель уже должна быть рядом с игроком."], "vehicle.create"],
      ["CallNativeAsync(ulong hash, params object[] args)", "Task<NativeResult>", "none", ["Chama uma native pelo hash. Exige --allow-natives e pode derrubar o jogo.", "Calls a native by hash. Requires --allow-natives and can crash the game.", "Вызывает натив по хешу. Нужен --allow-natives; может обрушить игру."], "native.call"]
    ] },
    { ns: "Npc", items: [
      ["GoToAsync(Vector3 to, float speed = 1)", "Task", "live", ["Linha reta; velocidade de 0,5 a 3.", "Straight line; speed 0.5 to 3.", "По прямой; скорость 0,5–3."], "npc.go_to"],
      ["StandStillAsync()", "Task", "live", ["Para o NPC.", "Stops the NPC.", "Останавливает NPC."], "npc.stand"],
      ["SetHeadingAsync(float degrees)", "Task", "part", ["Direção em graus, −360 a 360. O C# devolveu ok, mas a direção não foi medida.", "Heading in degrees, −360 to 360. C# returned ok, but the heading was not measured.", "Направление в градусах, −360–360. C# вернул ok, но направление не измерено."], "npc.heading"],
      ["DamageAsync(int amount)", "Task", "live", ["Aplica dano. Dano letal exige --allow-unverified.", "Applies damage. Lethal damage requires --allow-unverified.", "Наносит урон. Для смертельного нужен --allow-unverified."], "npc.damage"]
    ] },
    { ns: "Vehicle", items: [
      ["SeatOwnerAsync(int seat = 0)", "Task", "part", ["Senta o dono. Por C#, só o assento 0 foi executado; 3 a 15 exigem --allow-unverified.", "Seats the owner. From C#, only seat 0 was run; 3 to 15 require --allow-unverified.", "Сажает владельца. Из C# выполнено только место 0; для 3–15 нужен --allow-unverified."], "vehicle.seat"]
    ] },
    { ns: "GameEntity", items: [
      ["GetHealthAsync()", "Task<int>", "live", ["Vida de um NPC. Veículos exigem --allow-unverified.", "Health of an NPC. Vehicles require --allow-unverified.", "Здоровье NPC. Для транспорта нужен --allow-unverified."], "entity.get_health"],
      ["SetHealthAsync(int health)", "Task", "live", ["Define a vida de um NPC. Veículos e vida 0 exigem --allow-unverified.", "Sets an NPC's health. Vehicles and health 0 require --allow-unverified.", "Задаёт здоровье NPC. Для транспорта и 0 нужен --allow-unverified."], "entity.set_health"],
      ["DeleteAsync()", "Task", "live", ["Remove a entidade; um veículo precisa estar vazio.", "Removes the entity; a vehicle must be empty.", "Удаляет объект; транспорт должен быть пуст."], "entity.delete"]
    ] },
    { ns: "UiScreen", items: [
      ["UiScreen(string id, UiAnchor anchor = UiAnchor.Center, int width = 360, bool interactive = false, string? title = null)", "UiScreen", "sim", ["Painel sobre o jogo, com até 24 elementos e 3.072 bytes de JSON. Largura de 120 a 900. Interativo captura mouse e teclado; Esc sempre fecha.", "Panel over the game, with up to 24 elements and 3,072 bytes of JSON. Width 120 to 900. Interactive screens take mouse and keyboard; Esc always closes them.", "Панель поверх игры: до 24 элементов и 3072 байт JSON. Ширина 120–900. Интерактивный экран захватывает мышь и клавиатуру; Esc всегда закрывает."]],
      ["Text(string id, string text, int size = 16, string? color = null)", "UiScreen", "sim", ["Texto de 1 a 300 caracteres; tamanho de 10 a 40; cor #rrggbb.", "Text of 1 to 300 characters; size 10 to 40; color #rrggbb.", "Текст 1–300 символов; размер 10–40; цвет #rrggbb."]],
      ["Progress(string id, double value, double max = 100, string? color = null)", "UiScreen", "sim", ["Barra de progresso; max maior que 0.", "Progress bar; max greater than 0.", "Индикатор выполнения; max больше 0."]],
      ["Button(string id, string text, Func<Player, UiEvent, Task>? onClick = null, string? color = null)", "UiScreen", "sim", ["Botão, texto de até 60 caracteres. Exige tela interativa.", "Button, text up to 60 characters. Needs an interactive screen.", "Кнопка, текст до 60 символов. Нужен интерактивный экран."]],
      ["Input(string id, string placeholder = \"\", int maxLength = 64, Func<Player, UiEvent, Task>? onSubmit = null)", "UiScreen", "sim", ["Campo de uma linha, até 120 caracteres; Enter envia. Exige tela interativa. O texto fica visível: não use para senhas, e valide o que chega.", "Single-line field, up to 120 characters; Enter submits. Needs an interactive screen. The text is visible: not for passwords, and validate what arrives.", "Однострочное поле, до 120 символов; Enter отправляет. Нужен интерактивный экран. Текст виден: не для паролей; проверяйте полученное."]],
      ["OnClosed(Func<Player, Task> handler)", "UiScreen", "sim", ["O jogador fechou a tela com Esc. Não é chamado por HideAsync.", "The player closed the screen with Esc. Not called for HideAsync.", "Игрок закрыл экран клавишей Esc. Для HideAsync не вызывается."]]
    ] },
    { ns: "Player.Ui", items: [
      ["IsAvailable", "bool", "sim", ["O cliente anunciou ui.show.", "The client announced ui.show.", "Клиент объявил ui.show."]],
      ["IsOpen(string screenId)", "bool", "sim", ["A tela está aberta.", "The screen is open.", "Экран открыт."]],
      ["ShowAsync(UiScreen screen)", "Task", "sim", ["Mostra uma tela sobre o jogo, trocando a de mesmo id.", "Shows a screen over the game, replacing one with the same id.", "Показывает экран поверх игры, заменяя экран с тем же id."], "ui.show"],
      ["SetTextAsync(string screenId, string elementId, string text)", "Task", "sim", ["Altera o texto de um elemento.", "Changes an element's text.", "Меняет текст элемента."], "ui.update"],
      ["SetProgressAsync(string screenId, string elementId, double value)", "Task", "sim", ["Altera uma barra de progresso.", "Changes a progress bar.", "Меняет индикатор выполнения."], "ui.update"],
      ["HideAsync(string screenId)", "Task", "sim", ["Fecha uma tela.", "Closes a screen.", "Закрывает экран."], "ui.hide"],
      ["ClearAsync()", "Task", "sim", ["Fecha todas as telas.", "Closes all screens.", "Закрывает все экраны."], "ui.clear"],
      ["NotifyAsync(string text, UiNotice kind = UiNotice.Info, double seconds = 5)", "Task", "sim", ["Aviso temporário, de 1 a 30 segundos.", "Temporary notice, 1 to 30 seconds.", "Временное уведомление, 1–30 секунд."], "ui.notify"]
    ] }
  ],

  // Equivalentes prováveis de GTA V/RDR2; o nome real nesta build é desconhecido.
  // ev: run = executada no jogo; part = resultado parcial; static = só análise estática.
  known: {
    "b0e190742894a84b": { name: "TASK_GO_STRAIGHT_TO_COORD", ev: "run", params: ["ped", "params"], api: "Npc.GoToAsync", doc: "re",
      text: ["O ped anda em linha reta. A estrutura tem destino, velocidade em +0x10, tempo em ms em +0x14, raio em +0x1c e direção em +0x20 (40000 = nenhuma).", "The ped walks in a straight line. The structure has target, speed at +0x10, time in ms at +0x14, radius at +0x1c and heading at +0x20 (40000 = none).", "Пед идёт по прямой. В структуре: цель, скорость +0x10, время в мс +0x14, радиус +0x1c и направление +0x20 (40000 — нет)."] },
    "126ce6a66e641ec1": { name: "TASK_STAND_STILL", ev: "run", params: ["ped", "ms"], api: "Npc.StandStillAsync", doc: "re",
      text: ["O ped fica parado; −1 mantém sem prazo.", "The ped stands still; −1 holds indefinitely.", "Пед стоит на месте; −1 — без ограничения."] },
    "ba3b9ae430d463f9": { name: "SET_ENTITY_HEADING", ev: "run", params: ["entity", "radians"], api: "Npc.SetHeadingAsync", doc: "re",
      text: ["Direção em radianos, sentido anti-horário.", "Heading in radians, counter-clockwise.", "Направление в радианах, против часовой стрелки."] },
    "6780e0c26c46c5c8": { name: "TASK_ACHIEVE_HEADING", ev: "part", params: ["ped", "radians", "ms"], doc: "re",
      text: ["Vira o ped. No ensaio, a primeira virada obedeceu; a segunda, não.", "Turns the ped. In the trial, the first turn worked; the second did not.", "Поворачивает педа. В испытании первый поворот сработал, второй — нет."] },
    "8705c177a43bb734": { name: "TASK_GO_TO_COORD_ANY_MEANS", ev: "static", params: ["ped"], doc: "re",
      text: ["Identificação só estática.", "Static identification only.", "Определено только статически."] },
    "6471f11ff69d8a77": { name: "PLAYER_PED_ID", ev: "static", params: [], doc: "re",
      text: ["Devolve uma referência de 16 bytes; NativeResult só guarda os primeiros 8.", "Returns a 16-byte reference; NativeResult only keeps the first 8.", "Возвращает 16-байтную ссылку; NativeResult хранит только первые 8."] },
    "158c3f087dc97878": { name: "GET_ENTITY_HEALTH", ev: "run", params: ["entity"], api: "GameEntity.GetHealthAsync", doc: "ev",
      text: ["Vida da entidade; executada em peds por uma operação própria do executor.", "Entity health; run on peds through a dedicated executor operation.", "Здоровье объекта; выполнено на педах отдельной операцией исполнителя."] },
    "742054ea53d89812": { name: "SET_ENTITY_HEALTH", ev: "run", params: ["entity", "health", "attacker"], api: "GameEntity.SetHealthAsync", doc: "ev",
      text: ["Define a vida. Os dois últimos argumentos são interpretados como booleanos; o significado é incerto.", "Sets health. The last two arguments are interpreted as booleans; their meaning is uncertain.", "Задаёт здоровье. Последние два аргумента трактуются как логические; смысл не установлен."] },
    "7a68274ae9918309": { name: "SET_ENTITY_MAX_HEALTH", ev: "static", params: ["entity", "health"], doc: "ev",
      text: ["Identificação só estática; não exposta.", "Static identification only; not exposed.", "Определено только статически; не предоставляется."] },
    "29c0e72b968ea831": { name: "APPLY_DAMAGE_TO_PED", ev: "run", params: ["ped", "damage", "component", "attacker", "flag", "type"], api: "Npc.DamageAsync", doc: "ev",
      text: ["Aplica dano a um ped; só valores não letais e agressor nulo foram executados. Tipo −1 usa o padrão.", "Damages a ped; only non-lethal values and a null attacker were run. Type −1 uses the default.", "Наносит урон педу; выполнялись только несмертельные значения и пустой атакующий. Тип −1 — по умолчанию."] },
    "2871a7b6560a108e": { name: "CREATE_PED", ev: "static", params: ["model", "position", "heading"], doc: "ev",
      text: ["Candidata, só estática. O NPC da API usa outro caminho já executado.", "Candidate, static only. The API's NPC uses another path that has been run.", "Кандидат, только статически. NPC в API создаётся другим, уже проверенным путём."] },
    "c66e5c39d8f38065": { name: "CREATE_PED_INSIDE_VEHICLE", ev: "static", params: ["vehicle", "model"], doc: "re",
      text: ["Serviu de base para a criação de ped do projeto; a native em si não foi chamada.", "It was the basis for the project's ped creation; the native itself was not called.", "Послужил основой создания педов в проекте; сам натив не вызывался."] },
    "73b58f071df56f62": { name: "DELETE_VEHICLE", ev: "static", params: [], doc: "re",
      text: ["O caminho interno de remoção foi executado; a native em si, não.", "The internal removal path was run; the native itself was not.", "Внутренний путь удаления выполнялся, сам натив — нет."] },
    "d726b338ce1546bf": { name: "CREATE_VEHICLE (A)", ev: "static", params: [], doc: "re",
      text: ["Uma das natives que chegam à fila de criação de veículos (0x7920b0). A fila foi executada; a native, não. O rótulo é do projeto.", "One of the natives that reach the vehicle creation queue (0x7920b0). The queue was run; the native was not. The label is the project's.", "Один из нативов, ведущих к очереди создания транспорта (0x7920b0). Очередь выполнялась, натив — нет. Метка проекта."] },
    "e964952958def7b3": { name: "CREATE_VEHICLE (B)", ev: "static", params: [], doc: "re",
      text: ["Como a variante A; a diferença não foi determinada.", "Like variant A; the difference was not determined.", "Как вариант A; различие не установлено."] },
    "bae974aef471004c": { name: "CREATE_VEHICLE (C)", ev: "static", params: [], doc: "re",
      text: ["Como a variante A; a diferença não foi determinada.", "Like variant A; the difference was not determined.", "Как вариант A; различие не установлено."] },
    "f6740262543acd06": { name: "GET_PLAYER_WANTED_LEVEL", ev: "run", params: ["ped"], doc: "re",
      text: ["Lê o nível de procurado em player info +0x5f2c; devolveu 0 num jato com 4 estrelas no HUD, então não é confiável.", "Reads the wanted level at player info +0x5f2c; it returned 0 in a jet with 4 stars on the HUD, so it is not reliable.", "Читает уровень розыска в player info +0x5f2c; в самолёте при 4 звёздах на HUD вернул 0, поэтому ненадёжен."] },
    "6d738559b1b46693": { name: "CLEAR_PLAYER_WANTED_LEVEL", ev: "run", params: ["ped"], doc: "re",
      text: ["Zera score e nível de procurado do jogador; o nível pode voltar logo em seguida.", "Resets the wanted score and level of the player; the level may come back right after.", "Обнуляет счёт и уровень розыска игрока; уровень может сразу вернуться."] },
    "11dc91e6d75b42d3": { name: "SET_MAX_WANTED_LEVEL", ev: "static", params: ["level"], doc: "re",
      text: ["Limite global de procurado, no máximo 6. Não executada no jogo.", "Global wanted cap, at most 6. Not run in the game.", "Общий предел розыска, не более 6. В игре не выполнялось."] },
    "3cdc5451252f7504": { name: "SET_POLICE_IGNORE_PLAYER", ev: "static", params: ["ped", "toggle"], doc: "re",
      text: ["Liga ou desliga a flag 6 do ped. O efeito é inferido do nome; não executada no jogo.", "Sets or clears ped flag 6. The effect is inferred from the name; not run in the game.", "Ставит или снимает флаг педа 6. Эффект выведен из имени; в игре не выполнялось."] },
    "3bd903475a3c78c9": { name: "SET_ENTITY_INVINCIBLE", ev: "run", params: ["entity", "toggle"], doc: "re",
      text: ["Em peds, liga ou desliga a flag 1; com ela, APPLY_DAMAGE_TO_PED não reduziu a vida. Outros danos não foram medidos.", "On peds, sets or clears flag 1; with it, APPLY_DAMAGE_TO_PED did not reduce health. Other damage was not measured.", "Для педов ставит или снимает флаг 1; с ним APPLY_DAMAGE_TO_PED не уменьшал здоровье. Другой урон не измерялся."] }
  },
  // Rótulo só para grupos com natives identificadas; é uma pista, não o namespace original.
  groupHints: { "3c04080": "ENTITY", "44bbcb0": "TASK", "4a7e1c0": "VEHICLE", "4bc60c0": "PED", "4bf0670": "PED" },
  docs: { re: "../reverse-engineering.md", ev: "../evidence/csharp-game-api-static-20261129.md" }
};
