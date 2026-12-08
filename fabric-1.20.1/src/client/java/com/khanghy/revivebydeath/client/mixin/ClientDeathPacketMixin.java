package com.khanghy.revivebydeath.client.mixin;

import com.khanghy.revivebydeath.client.ReviveByDeathClient;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientPacketListener;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.network.protocol.game.ClientboundPlayerCombatKillPacket;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(ClientPacketListener.class)
public class ClientDeathPacketMixin {
	@Inject(method = "handlePlayerCombatKill", at = @At("TAIL"))
	private void revivebydeath$confirmDeath(ClientboundPlayerCombatKillPacket packet, CallbackInfo ci) {
		LocalPlayer player = Minecraft.getInstance().player;
		if (player != null && player.getId() == packet.getPlayerId()) {
			ReviveByDeathClient.confirmDeath(player);
		}
	}
}
