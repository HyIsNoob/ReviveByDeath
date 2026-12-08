package com.khanghy.revivebydeath.server;

public record ActivationResult(boolean allowed, Runnable consume, String failureReason, int requiredXpLevels) {
	public static final ActivationResult DENY = deny("activation requirement not met");

	public static ActivationResult allow(Runnable consume) {
		return new ActivationResult(true, consume, "", 0);
	}

	public static ActivationResult deny(String reason) {
		return deny(reason, 0);
	}

	public static ActivationResult denyXp(int requiredLevels) {
		return deny("need " + requiredLevels + " XP levels", requiredLevels);
	}

	private static ActivationResult deny(String reason, int requiredXpLevels) {
		return new ActivationResult(false, () -> {
		}, reason, requiredXpLevels);
	}
}
