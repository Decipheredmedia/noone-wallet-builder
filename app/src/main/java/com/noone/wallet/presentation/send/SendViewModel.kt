package com.noone.wallet.presentation.send

import androidx.lifecycle.SavedStateHandle
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.noone.wallet.domain.model.Transaction
import com.noone.wallet.domain.usecase.transaction.SendTransactionUseCase
import com.noone.wallet.presentation.navigation.Screen
import com.noone.wallet.util.Result
import dagger.hilt.android.lifecycle.HiltViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import javax.inject.Inject

data class SendUiState(
    val isLoading: Boolean = false,
    val error: String? = null,
    val success: Boolean = false,
    val sentTransaction: Transaction? = null,
    val preselectedAssetId: String = "",
)

@HiltViewModel
class SendViewModel @Inject constructor(
    private val sendTransactionUseCase: SendTransactionUseCase,
    savedStateHandle: SavedStateHandle,
) : ViewModel() {

    private val _uiState = MutableStateFlow(
        SendUiState(preselectedAssetId = savedStateHandle[Screen.Args.ASSET_ID] ?: "")
    )
    val uiState: StateFlow<SendUiState> = _uiState.asStateFlow()

    fun send(toAddress: String, amount: String, assetId: String) {
        viewModelScope.launch {
            _uiState.update { it.copy(isLoading = true, error = null) }
            when (val result = sendTransactionUseCase(toAddress, amount, assetId)) {
                is Result.Success -> _uiState.update {
                    it.copy(isLoading = false, success = true, sentTransaction = result.data)
                }
                is Result.Error -> _uiState.update {
                    it.copy(isLoading = false, error = result.message ?: "Failed to send transaction.")
                }
                is Result.Loading -> Unit
            }
        }
    }

    fun clearError() {
        _uiState.update { it.copy(error = null) }
    }
}
