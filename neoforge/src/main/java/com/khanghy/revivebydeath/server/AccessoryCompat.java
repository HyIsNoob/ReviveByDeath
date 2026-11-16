package com.khanghy.revivebydeath.server;

import java.lang.reflect.Method;
import java.util.List;
import java.util.Optional;
import java.util.function.Predicate;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.Items;

public final class AccessoryCompat {
	private AccessoryCompat() {
	}

	public static boolean hasTotem(LivingEntity entity) {
		if (entity == null) {
			return false;
		}
		return hasCharmOfUndyingTotem(entity)
				|| hasCuriosTotem(entity)
				|| hasTrinketsTotem(entity)
				|| hasAccessoriesTotem(entity);
	}

	public static boolean consumeTotem(LivingEntity entity) {
		if (entity == null) {
			return false;
		}
		if (consumeCharmOfUndyingTotem(entity)) {
			return true;
		}
		if (consumeCuriosTotem(entity)) {
			return true;
		}
		if (consumeTrinketsTotem(entity)) {
			return true;
		}
		return consumeAccessoriesTotem(entity);
	}

	// 1. Charm of Undying (Specialized totem charm integration)
	private static boolean hasCharmOfUndyingTotem(LivingEntity entity) {
		try {
			Class<?> couClass = Class.forName("com.illusivesoulworks.charmofundying.CharmOfUndyingCommonMod");
			Method getProvider = couClass.getMethod("getEffectProvider", LivingEntity.class);
			Optional<?> opt = (Optional<?>) getProvider.invoke(null, entity);
			return opt != null && opt.isPresent();
		} catch (Throwable ignored) {
			return false;
		}
	}

	private static boolean consumeCharmOfUndyingTotem(LivingEntity entity) {
		try {
			Class<?> couClass = Class.forName("com.illusivesoulworks.charmofundying.CharmOfUndyingCommonMod");
			Method getProvider = couClass.getMethod("getEffectProvider", LivingEntity.class);
			Optional<?> opt = (Optional<?>) getProvider.invoke(null, entity);
			if (opt != null && opt.isPresent()) {
				Object pair = opt.get();
				Method getSecond = pair.getClass().getMethod("getSecond");
				ItemStack stack = (ItemStack) getSecond.invoke(pair);
				if (stack != null && !stack.isEmpty()) {
					stack.shrink(1);
					return true;
				}
			}
		} catch (Throwable ignored) {
		}
		return false;
	}

	// 2. Curios API (Forge / NeoForge 1.20.1 & 1.21.1)
	private static boolean hasCuriosTotem(LivingEntity entity) {
		try {
			Class<?> apiClass = Class.forName("top.theillusivec4.curios.api.CuriosApi");
			Object helper = apiClass.getMethod("getCuriosHelper").invoke(null);
			if (helper == null) {
				return false;
			}

			// Try 1: findFirstCurio(LivingEntity, Item)
			try {
				Method findFirst = helper.getClass().getMethod("findFirstCurio", LivingEntity.class, net.minecraft.world.item.Item.class);
				Optional<?> opt = (Optional<?>) findFirst.invoke(helper, entity, Items.TOTEM_OF_UNDYING);
				if (opt != null && opt.isPresent()) {
					return true;
				}
			} catch (Throwable ignored) {
			}

			// Try 2: getEquippedCurios(LivingEntity) slot scan
			try {
				Method getEquipped = helper.getClass().getMethod("getEquippedCurios", LivingEntity.class);
				Optional<?> optHandler = (Optional<?>) getEquipped.invoke(helper, entity);
				if (optHandler != null && optHandler.isPresent()) {
					Object handler = optHandler.get();
					Method getSlots = handler.getClass().getMethod("getSlots");
					Method getStackInSlot = handler.getClass().getMethod("getStackInSlot", int.class);
					int slots = (int) getSlots.invoke(handler);
					for (int i = 0; i < slots; i++) {
						ItemStack stack = (ItemStack) getStackInSlot.invoke(handler, i);
						if (stack != null && !stack.isEmpty() && stack.is(Items.TOTEM_OF_UNDYING)) {
							return true;
						}
					}
				}
			} catch (Throwable ignored) {
			}

			// Try 3: findFirstCurio with Predicate
			try {
				Method findFirstPred = helper.getClass().getMethod("findFirstCurio", LivingEntity.class, Predicate.class);
				Predicate<ItemStack> predicate = s -> s != null && s.is(Items.TOTEM_OF_UNDYING);
				Optional<?> optPred = (Optional<?>) findFirstPred.invoke(helper, entity, predicate);
				if (optPred != null && optPred.isPresent()) {
					return true;
				}
			} catch (Throwable ignored) {
			}
		} catch (Throwable ignored) {
		}
		return false;
	}

	private static boolean consumeCuriosTotem(LivingEntity entity) {
		try {
			Class<?> apiClass = Class.forName("top.theillusivec4.curios.api.CuriosApi");
			Object helper = apiClass.getMethod("getCuriosHelper").invoke(null);
			if (helper == null) {
				return false;
			}

			// Try 1: findFirstCurio(LivingEntity, Item)
			try {
				Method findFirst = helper.getClass().getMethod("findFirstCurio", LivingEntity.class, net.minecraft.world.item.Item.class);
				Optional<?> opt = (Optional<?>) findFirst.invoke(helper, entity, Items.TOTEM_OF_UNDYING);
				if (opt != null && opt.isPresent()) {
					Object result = opt.get();
					Method stackMethod = result.getClass().getMethod("stack");
					ItemStack stack = (ItemStack) stackMethod.invoke(result);
					if (stack != null && !stack.isEmpty()) {
						stack.shrink(1);
						return true;
					}
				}
			} catch (Throwable ignored) {
			}

			// Try 2: getEquippedCurios(LivingEntity) slot scan & shrink
			try {
				Method getEquipped = helper.getClass().getMethod("getEquippedCurios", LivingEntity.class);
				Optional<?> optHandler = (Optional<?>) getEquipped.invoke(helper, entity);
				if (optHandler != null && optHandler.isPresent()) {
					Object handler = optHandler.get();
					Method getSlots = handler.getClass().getMethod("getSlots");
					Method getStackInSlot = handler.getClass().getMethod("getStackInSlot", int.class);
					int slots = (int) getSlots.invoke(handler);
					for (int i = 0; i < slots; i++) {
						ItemStack stack = (ItemStack) getStackInSlot.invoke(handler, i);
						if (stack != null && !stack.isEmpty() && stack.is(Items.TOTEM_OF_UNDYING)) {
							stack.shrink(1);
							return true;
						}
					}
				}
			} catch (Throwable ignored) {
			}
		} catch (Throwable ignored) {
		}
		return false;
	}

	// 3. Trinkets API (Fabric 1.20.1 & 1.21.1)
	private static boolean hasTrinketsTotem(LivingEntity entity) {
		try {
			Class<?> apiClass = Class.forName("dev.emi.trinkets.api.TrinketsApi");
			Method getComponent = apiClass.getMethod("getTrinketComponent", LivingEntity.class);
			Optional<?> optComp = (Optional<?>) getComponent.invoke(null, entity);
			if (optComp != null && optComp.isPresent()) {
				Object comp = optComp.get();
				Method isEquipped = comp.getClass().getMethod("isEquipped", net.minecraft.world.item.Item.class);
				return (boolean) isEquipped.invoke(comp, Items.TOTEM_OF_UNDYING);
			}
		} catch (Throwable ignored) {
		}
		return false;
	}

	private static boolean consumeTrinketsTotem(LivingEntity entity) {
		try {
			Class<?> apiClass = Class.forName("dev.emi.trinkets.api.TrinketsApi");
			Method getComponent = apiClass.getMethod("getTrinketComponent", LivingEntity.class);
			Optional<?> optComp = (Optional<?>) getComponent.invoke(null, entity);
			if (optComp != null && optComp.isPresent()) {
				Object comp = optComp.get();
				Method getEquipped = comp.getClass().getMethod("getEquipped", net.minecraft.world.item.Item.class);
				List<?> list = (List<?>) getEquipped.invoke(comp, Items.TOTEM_OF_UNDYING);
				if (list != null && !list.isEmpty()) {
					Object tuple = list.get(0);
					Method getB = tuple.getClass().getMethod("getB");
					ItemStack stack = (ItemStack) getB.invoke(tuple);
					if (stack != null && !stack.isEmpty()) {
						stack.shrink(1);
						return true;
					}
				}
			}
		} catch (Throwable ignored) {
		}
		return false;
	}

	// 4. Accessories API (Fabric / NeoForge / Forge)
	private static boolean hasAccessoriesTotem(LivingEntity entity) {
		try {
			Class<?> capClass = Class.forName("io.wispforest.accessories.api.AccessoriesCapability");
			Method get = capClass.getMethod("get", LivingEntity.class);
			Object cap = get.invoke(null, entity);
			if (cap != null) {
				Method isEquipped = cap.getClass().getMethod("isEquipped", net.minecraft.world.item.Item.class);
				return (boolean) isEquipped.invoke(cap, Items.TOTEM_OF_UNDYING);
			}
		} catch (Throwable ignored) {
		}
		return false;
	}

	private static boolean consumeAccessoriesTotem(LivingEntity entity) {
		try {
			Class<?> capClass = Class.forName("io.wispforest.accessories.api.AccessoriesCapability");
			Method get = capClass.getMethod("get", LivingEntity.class);
			Object cap = get.invoke(null, entity);
			if (cap != null) {
				Method getFirstEquipped = cap.getClass().getMethod("getFirstEquipped", net.minecraft.world.item.Item.class);
				Object entry = getFirstEquipped.invoke(cap, Items.TOTEM_OF_UNDYING);
				if (entry != null) {
					Method stackMethod = entry.getClass().getMethod("stack");
					ItemStack stack = (ItemStack) stackMethod.invoke(entry);
					if (stack != null && !stack.isEmpty()) {
						stack.shrink(1);
						return true;
					}
				}
			}
		} catch (Throwable ignored) {
		}
		return false;
	}
}
