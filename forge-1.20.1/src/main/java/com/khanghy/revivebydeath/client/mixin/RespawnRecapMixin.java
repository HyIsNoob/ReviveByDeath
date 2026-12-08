package com.khanghy.revivebydeath.client.mixin;

import com.khanghy.revivebydeath.client.ReviveByDeathClient;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Pseudo;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Pseudo
@Mixin(targets = "net.dialingspoon.respawnrecap.client.RecapController", remap = false)
public class RespawnRecapMixin {
	@Inject(method = "startDeathReplay", at = @At("HEAD"), cancellable = true, require = 0, remap = false)
	private static void revivebydeath$requireConfirmedDeath(Minecraft client, CallbackInfo ci) {
		// Zero client health alone does not mean the server committed a death.
		if (!ReviveByDeathClient.consumeDeathConfirmation(client.player)) {
			ci.cancel();
		}
	}
}
