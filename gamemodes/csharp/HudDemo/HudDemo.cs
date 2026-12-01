using Vita.Server;

namespace Vita.Gamemodes;

/// <summary>Shows every message type of the game's own HUD, one after the other.</summary>
public sealed class HudDemo : GameScript
{
    private readonly HashSet<string> _started = new();

    public override Task OnPlayerJoinedAsync(Player player) => ShowAsync(player);
    public override Task OnCapabilitiesAsync(Player player) => ShowAsync(player);
    public override Task OnPlayerLeftAsync(Player player, string reason)
    {
        _started.Remove(player.Id);
        return Task.CompletedTask;
    }

    private async Task ShowAsync(Player player)
    {
        if (!player.Ui.CanMessage || !_started.Add(player.Id)) return;
        try
        {
            await player.Ui.SpinnerAsync("Carregando o VITA…");
            await Task.Delay(4000);
            await player.Ui.HideSpinnerAsync();
            foreach (var style in Enum.GetValues<HudStyle>())
            {
                if (!player.Connected) return;
                var title = style is HudStyle.Toast or HudStyle.Big or HudStyle.Panel ? "VITA" : null;
                var detail = style == HudStyle.Big ? "detalhe" : null;
                await player.Ui.MessageAsync(style, $"{style}: olá, {player.Name}!", title, detail, 4);
                await Task.Delay(6000);
            }
            await player.Ui.MessageAsync(HudStyle.Toast, "Toast sem título", seconds: 4);
            Server.Log($"HudDemo concluido para {player.Name}");
        }
        catch (CommandException e) { Server.Log($"HudDemo {player.Name}: {e.Code}"); }
    }
}
