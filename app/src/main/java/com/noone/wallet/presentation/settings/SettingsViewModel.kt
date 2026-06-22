package com.noone.wallet.presentation.settings

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.noone.wallet.domain.repository.PreferencesRepository
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.launchIn
import kotlinx.coroutines.flow.onEach
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import javax.inject.Inject

data class SettingsUiState(
    val isBiometricEnabled: Boolean = false,
    val displayCurrency: String = "USD",
)

@HiltViewModel
class SettingsViewModel @Inject constructor(
    private val preferencesRepository: PreferencesRepository,
) : ViewModel() {

    private val _uiState = MutableStateFlow(SettingsUiState())
    val uiState: StateFlow<SettingsUiState> = _uiState.asStateFlow()

    init {
        preferencesRepository.isBiometricEnabled.onEach { enabled ->
            _uiState.update { it.copy(isBiometricEnabled = enabled) }
        }.launchIn(viewModelScope)

        preferencesRepository.displayCurrency.onEach { currency ->
            _uiState.update { it.copy(displayCurrency = currency) }
        }.launchIn(viewModelScope)
    }

    fun setBiometricEnabled(enabled: Boolean) {
        viewModelScope.launch { preferencesRepository.setBiometricEnabled(enabled) }
    }

    fun setDisplayCurrency(currency: String) {
        viewModelScope.launch { preferencesRepository.setDisplayCurrency(currency) }
    }
}
