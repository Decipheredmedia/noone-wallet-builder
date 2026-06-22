package com.noone.wallet.presentation.theme

import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme

val DarkColorScheme = darkColorScheme(
    primary = Purple80,
    onPrimary = OnDark,
    primaryContainer = Purple40,
    onPrimaryContainer = OnDark,
    secondary = Teal80,
    onSecondary = OnDark,
    secondaryContainer = Teal40,
    onSecondaryContainer = OnDark,
    tertiary = Coral80,
    onTertiary = OnDark,
    background = DarkBackground,
    onBackground = OnDark,
    surface = DarkSurface,
    onSurface = OnDark,
    surfaceVariant = DarkSurfaceVariant,
    onSurfaceVariant = OnDarkVariant,
    outline = DarkOutline,
    error = ErrorRed,
    onError = OnDark,
)

val LightColorScheme = lightColorScheme(
    primary = Purple60,
    onPrimary = LightBackground,
    primaryContainer = LightSurfaceVariant,
    onPrimaryContainer = OnLight,
    secondary = Teal60,
    onSecondary = LightBackground,
    secondaryContainer = LightSurfaceVariant,
    onSecondaryContainer = OnLight,
    tertiary = Coral60,
    onTertiary = LightBackground,
    background = LightBackground,
    onBackground = OnLight,
    surface = LightSurface,
    onSurface = OnLight,
    surfaceVariant = LightSurfaceVariant,
    onSurfaceVariant = OnLightVariant,
    outline = LightOutline,
    error = ErrorRed,
    onError = LightBackground,
)
