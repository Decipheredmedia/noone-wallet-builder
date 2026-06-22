package com.noone.wallet.presentation.navigation

/** Every distinct destination in the app is represented here. */
sealed class Screen(val route: String) {

    // --- Onboarding ---
    data object Welcome : Screen("welcome")
    data object CreateWallet : Screen("create_wallet")
    data object ImportWallet : Screen("import_wallet")

    // --- Main app tabs ---
    data object Home : Screen("home")
    data object Send : Screen("send/{${Args.ASSET_ID}}") {
        fun createRoute(assetId: String = "") = "send/$assetId"
    }
    data object Receive : Screen("receive/{${Args.ADDRESS}}") {
        fun createRoute(address: String) = "receive/$address"
    }
    data object Transactions : Screen("transactions")
    data object Settings : Screen("settings")

    object Args {
        const val ASSET_ID = "assetId"
        const val ADDRESS = "address"
    }
}
