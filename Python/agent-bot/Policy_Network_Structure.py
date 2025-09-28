import torch.nn as nn
from torch import Tensor
import torch

def pick_nhead(d_model):
    # مقسوم‌علیه‌های d_model
    divisors = [i for i in range(1, d_model+1) if d_model % i == 0]
    # بهترین انتخاب: دیکه حدود 4 تا 8 باشه
    best = min(divisors, key=lambda h: abs((d_model//h) - 8))
    return best


class PolicyNetwork(nn.Module):
	def __init__(self, win_size , n_feature):
		"""
		## params :
			### win_size: window size of data. Trained on : 5
			### n_feature: Positins; '0 as Buy', '1 as Sell', '2 as Hold(do nothing)'

		## Structure:
			### layers:
				#### norm_all :
					A layer for normalizing Data.
					pros: 
						- Optimized PArameter Over Trainig Process
				#### i_know :
					A `LSTM` Network, for predict later Values
				#### i_see:
					A `CNN` model to finding 'Hidden features' in values in a window size
				#### i_decide:
					A Fully Connected Network, to  decide on what position should be !
		
		# How to use model:
		after data feed to the network and labels generated. use the following code to figure out what label has be generated
		```
		import torch.nn.functional as F
		from torch.distributions import Categorical
		with torch.no_grad():
			probs  = F.softmax(agent(state), dim=-1) 
			m = Categorical(probs)
			action = m.sample().squeeze(0).item()
		```
		"""
		super(PolicyNetwork, self).__init__()

		self.norm_all = nn.LayerNorm(n_feature)
		
		# self.i_know = nn.LSTM(input_size=n_feature, 
		# 				hidden_size=n_feature,
		# 				  num_layers= 128,
		# 				  batch_first=True,
		# 				  bidirectional= True
		# 				  )
		nhead = pick_nhead(n_feature)

        # Positional Encoding (simple learnable or sinusoidal). We'll do a learnable here:
		self.pos_embedding = nn.Parameter(torch.zeros(1, win_size, n_feature))

		# Transformer Encoder
		encoder_layer = nn.TransformerEncoderLayer(
			d_model=n_feature,
			nhead=nhead,
			dim_feedforward=128,
			dropout=0.5,
			activation="relu",
			# batch_first=True
		)
		self.transformer_encoder = nn.TransformerEncoder(encoder_layer, num_layers=12)

		# self.i_see = nn.Sequential(
		# 	nn.Conv1d(in_channels=win_size, out_channels=win_size, kernel_size=7, padding='same'),
		# 	nn.BatchNorm1d(win_size),
		# 	nn.LeakyReLU(),
		# 	nn.Conv1d(in_channels=win_size, out_channels=win_size, kernel_size=5, padding='same'),
		# 	nn.BatchNorm1d(win_size),
		# 	nn.LeakyReLU(),
		# 	nn.Conv1d(in_channels=win_size, out_channels=win_size, kernel_size=3, padding='same'),
		# 	nn.BatchNorm1d(win_size),
		# 	nn.LeakyReLU()
		# 	)

		self.i_decide = nn.Sequential(
			nn.Flatten(),
			nn.LayerNorm(win_size * n_feature),
			nn.Linear(win_size * n_feature , 1024), 
			nn.Dropout(.5),
			nn.ReLU(),
			nn.Linear(1024, 512), 
			nn.ReLU(),
			nn.Linear(512, 3), 
			# # -------------------------------------
			# nn.Linear(128, 812), # fc1
			# nn.Dropout(.5),
			# nn.ReLU(),
			# nn.Linear(812, 128), # fc2
			# nn.ReLU(),
			# nn.Linear(128, 3), # out
	
		)


	def forward(self, X: Tensor) -> Tensor:
		"""
		src shape: [batch_size, seq_length, feature_size]
		"""
		batch_size, seq_len = X.shape
		X = X + self.pos_embedding[ :seq_len, :]
		# Transformer expects shape: [sequence_length, batch_size, d_model]
		X = X.permute(1, 0, 2)  # -> [seq_length, batch_size, d_model]
		# X : Tensor = self.norm_all(X).unsqueeze(0)
		# iknow, _  = self.i_know(x)
		encode = self.transformer_encoder(X)	
		# iknow  = self.i_know(x)
		# isee : Tensor = self.i_see(x)
		
		# whathpend =  torch.cat([iknow, isee], dim=1) #isee + iknow.tanh()
		out = self.i_decide(encode.unsqueeze(0))	

		return out




# # تبدیل observation به بردار 1D برای ورودی شبکه
# def preprocess_obs(obs : np.ndarray | Tensor) -> torch.Tensor:
# 	return torch.tensor(obs, dtype=torch.float32)
