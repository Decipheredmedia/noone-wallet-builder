package com.noone.wallet.presentation.navigation

import androidx.compose.runtime.Composable
import androidx.navigation.NavType
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import androidx.navigation.navArgument
import com.noone.wallet.presentation.home.HomeScreen
import com.noone.wallet.presentation.onboarding.CreateWalletScreen
import com.noone.wallet.presentation.onboarding.ImportWalletScreen
import com.noone.wallet.presentation.onboarding.WelcomeScreen
import com.noone.wallet.presentation.receive.ReceiveScreen
import com.noone.wallet.presentation.send.SendScreen
import com.noone.wallet.presentation.settings.SettingsScreen
import com.noone.wallet.presentation.transactions.TransactionsScreen

@Composable
fun WalletNavGraph(startWithOnboarding: Boolean) {
    val navController = rememberNavController()
    val startDestination = if (startWithOnboarding) Screen.Welcome.route else Screen.Home.route

    NavHost(
        navController = navController,
        startDestination = startDestination,
    ) {
        // ---- Onboarding flow ----
        composable(Screen.Welcome.route) {
            WelcomeScreen(
                onCreateWallet = { navController.navigate(Screen.CreateWallet.route) },
                onImportWallet = { navController.navigate(Screen.ImportWallet.route) },
            )
        }

        composable(Screen.CreateWallet.route) {
            CreateWalletScreen(
                onWalletCreated = {
                    navController.navigate(Screen.Home.route) {
                        popUpTo(Screen.Welcome.route) { inclusive = true }
                    }
                },
                onBack = { navController.popBackStack() },
            )
        }

        composable(Screen.ImportWallet.route) {
            ImportWalletScreen(
                onWalletImported = {
                    navController.navigate(Screen.Home.route) {
                        popUpTo(Screen.Welcome.route) { inclusive = true }
                    }
                },
                onBack = { navController.popBackStack() },
            )
        }

        // ---- Main app ----
        composable(Screen.Home.route) {
            HomeScreen(
                onSend = { assetId -> navController.navigate(Screen.Send.createRoute(assetId)) },
                onReceive = { address -> navController.navigate(Screen.Receive.createRoute(address)) },
                onHistory = { navController.navigate(Screen.Transactions.route) },
                onSettings = { navController.navigate(Screen.Settings.route) },
            )
        }

        composable(
            route = Screen.Send.route,
            arguments = listOf(navArgument(Screen.Args.ASSET_ID) {
                type = NavType.StringType
                defaultValue = ""
            }),
        ) {
            SendScreen(onBack = { navController.popBackStack() })
        }

        composable(
            route = Screen.Receive.route,
            arguments = listOf(navArgument(Screen.Args.ADDRESS) {
                type = NavType.StringType
                defaultValue = ""
            }),
        ) {
            ReceiveScreen(onBack = { navController.popBackStack() })
        }

        composable(Screen.Transactions.route) {
            TransactionsScreen(onBack = { navController.popBackStack() })
        }

        composable(Screen.Settings.route) {
            SettingsScreen(onBack = { navController.popBackStack() })
        }
    }
}
