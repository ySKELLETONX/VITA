using Vita.Server;

/// <summary>
/// Natives from a script: queries, an action checked by reading it back, an entity returned by one native and given to
/// another, and output parameters. Needs a player whose bridge was started with --engine-teleport --allow-natives.
/// </summary>
public sealed class NativesDemo : GameScript
{
    public override async Task OnPlayerJoinedAsync(Player player)
    {
        if (!player.Supports("native.call")) { Server.Log($"natives: {player.Name} does not accept natives"); return; }
        try { await RunAsync(player); }
        catch (CommandException e) { Server.Log($"natives: {player.Name} stopped with {e.Code}"); }
    }

    private async Task RunAsync(Player player)
    {
        while (player.Pose is null && player.Connected) await Task.Delay(200);
        if (player.Pose is not { } here) return;
        var me = NativeArg.LocalPed;

        // Queries: by constant or by name.
        var health = await player.CallNativeAsync(NativeHash.ENTITY.GET_ENTITY_HEALTH, me);
        var at = await player.CallNativeAsync("GET_ENTITY_COORDS", me, true);
        var hour = await player.CallNativeAsync(NativeHash.CLOCK.GET_CLOCK_HOURS);
        Server.Log($"natives: health={health.AsInt} at={at.AsVector3} hour={hour.AsInt}");

        // Output parameters: NativeArg.Out, read from Outs in order.
        var ground = await player.CallNativeAsync("GET_GROUND_Z_AND_NORMAL_FOR_3D_COORD", at.AsVector3, NativeArg.Out, NativeArg.Out);
        Server.Log($"natives: ground={ground.AsBool} {ground.Outs[0]} {ground.Outs[1]}");

        var npc = await player.CreateNpcAsync(here with { X = here.X + 3 });
        var car = await player.CreateVehicleAsync(GameHash.Model("akane"), here with { X = here.X + 8 });
        try
        {
            await player.CallNativeAsync(NativeHash.ENTITY.SET_ENTITY_ALPHA, npc, 128, false);
            var alpha = await player.CallNativeAsync(NativeHash.ENTITY.GET_ENTITY_ALPHA, npc);
            await player.CallNativeAsync(NativeHash.PED.SET_PED_INTO_VEHICLE, npc, car, 0);
            await Task.Delay(1500);

            // An entity comes back as a NativeRef and goes on to another native.
            var ride = await player.CallNativeAsync(NativeHash.PED.GET_VEHICLE_PED_IS_USING, npc, false);
            var model = await player.CallNativeAsync(NativeHash.ENTITY.GET_ENTITY_MODEL, ride.AsEntity);
            Server.Log($"natives: alpha={alpha.AsInt} in a vehicle={!ride.AsEntity.IsNull} model=0x{model.Raw:x16}");

            await player.CallNativeAsync(NativeHash.TASK.TASK_LEAVE_ANY_VEHICLE, npc, 0, 16);
            await Task.Delay(4000);
            await player.CallNativeAsync(NativeHash.TASK.TASK_WANDER_STANDARD, npc, 0f, 0);
            await Task.Delay(4000);
            var walking = await player.CallNativeAsync("IS_PED_WALKING", npc);
            Server.Log($"natives: walking={walking.AsBool}");
        }
        finally
        {
            await npc.DeleteAsync();
            await car.DeleteAsync();
        }
        Server.Log("natives: done");
    }
}
