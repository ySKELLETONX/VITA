using Vita.Server;

namespace Vita.Gamemodes;

public sealed class WelcomeMotorcycle : GameScript
{
    private const string Welcome = "Bem-vindo ao VITA! Sua moto vai aparecer ao seu lado.";
    private readonly HashSet<string> _notified = new();

    public override async Task OnPlayerJoinedAsync(Player player)
    {
        try { await player.SendMessageAsync(Welcome); }
        catch (CommandException e) { Server.Log($"boas-vindas para {player.Name}: {e.Code}"); }
        await NotifyAsync(player);

        // A ponte pode anunciar comandos e pose depois da entrada do jogador.
        for (var attempt = 0; attempt < 150 && player.Connected; attempt++)
        {
            if (player.Supports("vehicle.create") && player.Pose is { } here)
            {
                try
                {
                    // Veiculo particular deste jogador, quatro unidades ao lado da posicao recebida.
                    await player.CreateVehicleAsync(GameHash.Model("esskey"), here with { X = here.X + 4 });
                    Server.Log($"moto criada para {player.Name} na sala {player.Room}");
                }
                catch (CommandException e) { Server.Log($"moto para {player.Name}: {e.Code}"); }
                return;
            }

            await Task.Delay(200);
        }
        if (player.Connected) Server.Log($"moto para {player.Name}: ponte sem vehicle.create ou pose apos 30 s");
    }

    public override Task OnCapabilitiesAsync(Player player) => NotifyAsync(player);

    public override Task OnPlayerLeftAsync(Player player, string reason)
    {
        _notified.Remove(player.Id);
        return Task.CompletedTask;
    }

    private async Task NotifyAsync(Player player)
    {
        if (!player.Ui.IsAvailable || !_notified.Add(player.Id)) return;
        try { await player.Ui.NotifyAsync(Welcome, UiNotice.Success, 8); }
        catch (CommandException e)
        {
            _notified.Remove(player.Id);
            Server.Log($"aviso para {player.Name}: {e.Code}");
        }
    }
}
