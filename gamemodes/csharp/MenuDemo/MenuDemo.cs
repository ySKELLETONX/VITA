using Vita.Server;

namespace Vita.Gamemodes;

/// <summary>A garage with the game's own HUD: a map icon, a button prompt and a D-pad menu. No extra window.</summary>
public sealed class MenuDemo : GameScript
{
    private readonly Dictionary<string, Blip> _blips = new();
    private readonly HashSet<string> _started = new();

    public override Task OnPlayerJoinedAsync(Player player) => StartAsync(player);
    public override Task OnCapabilitiesAsync(Player player) => StartAsync(player);
    public override Task OnPlayerLeftAsync(Player player, string reason)
    {
        _started.Remove(player.Id);
        _blips.Remove(player.Id);
        return Task.CompletedTask;
    }

    private async Task StartAsync(Player player)
    {
        if (!player.Ui.CanMenu || !_started.Add(player.Id)) return;
        for (var i = 0; i < 150 && player.Connected && player.Pose is null; i++) await Task.Delay(200);
        if (player.Pose is not { } here) return;
        await Safe(player, async () =>
        {
            _blips[player.Id] = await player.CreateBlipAsync(BlipStyle.Friendly, here with { X = here.X + 15 }, "Garagem VITA", "blip_car");
            await OfferAsync(player);
        });
    }

    private Task OfferAsync(Player player) =>
        player.Ui.ShowPromptAsync(new HudPrompt("garage", HudButton.Up, "Abrir garagem", OpenAsync, holdMs: 800));

    private Task OpenAsync(Player player) => Safe(player, async () =>
    {
        await player.Ui.HidePromptAsync("garage");
        await player.Ui.ShowMenuAsync(new HudMenu("garage-menu", "Garagem VITA")
            .Labels("Anterior", "Próximo", "Escolher", "Fechar")
            .Item("bike", "Moto", p => SpawnAsync(p, "esskey"))
            .Item("points", "Ganhar pontos", p => Safe(p, () => p.Ui.MessageAsync(HudStyle.Score, "VITA", amount: 100)))
            .Item("move", "Mover o ícone do mapa", MoveBlipAsync)
            .Item("close", "Sair", p => Safe(p, async () =>
            {
                await p.Ui.HideMenuAsync();
                await OfferAsync(p);
            }))
            .OnClosed(p => Safe(p, () => OfferAsync(p))));
    });

    private Task SpawnAsync(Player player, string model) => Safe(player, async () =>
    {
        if (player.Pose is not { } here) return;
        await player.CreateVehicleAsync(GameHash.Model(model), here with { X = here.X + 4 });
        await player.Ui.MessageAsync(HudStyle.Toast, "Sua moto chegou", title: "Garagem", icon: "contact_default", color: "#ffd464");
    });

    private Task MoveBlipAsync(Player player) => Safe(player, async () =>
    {
        if (player.Pose is not { } here || !_blips.TryGetValue(player.Id, out var blip)) return;
        await blip.MoveAsync(here with { Y = here.Y + 20 });
        await blip.SetNameAsync("Garagem VITA (movida)");
        await player.Ui.MessageAsync(HudStyle.Notice, "Ícone movido");
    });

    private async Task Safe(Player player, Func<Task> action)
    {
        try { await action(); }
        catch (CommandException e) { Server.Log($"MenuDemo {player.Name}: {e.Code}"); }
    }
}
