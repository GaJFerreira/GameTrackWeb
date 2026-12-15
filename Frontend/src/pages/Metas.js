import React, { useState, useEffect } from 'react';
import { FaBullseye, FaPlus, FaCalendarAlt, FaGamepad, FaTrash } from 'react-icons/fa'; 
import { toast } from 'react-toastify';
import api from '../services/api';

const Metas = () => {
  const [goals, setGoals] = useState([]);
  const [loading, setLoading] = useState(true);
  const [newGoal, setNewGoal] = useState({ game: '', type: 'CONCLUSAO', target: '', deadline: '' });
  const [libraryGames, setLibraryGames] = useState([]);

  useEffect(() => {
    const fetchGoals = async () => {
      try {
        const authResponse = await api.get('/auth/me');
        const uid = authResponse.data.user.uid;
        
        const response = await api.get(`/metas/${uid}`);
        setGoals(response.data);
        const gamesResponse = await api.get(`/games/${uid}`);
        const sortedGames = gamesResponse.data.sort((a, b) => a.name.localeCompare(b.name));
        setLibraryGames(sortedGames);

      } catch (error) {
        console.error("Erro ao carregar metas", error);
      } finally {
        setLoading(false);
      }
    };
    fetchGoals();
  }, []);

  const handleAddGoal = async (e) => {
    e.preventDefault();
    
    if (!newGoal.game || (newGoal.type === 'TEMPO' && !newGoal.target)) {
        toast.error('Selecione um jogo e informe o alvo em horas para metas de tempo.');
        return;
    }

    try {
        const authResponse = await api.get('/auth/me');
        const uid = authResponse.data.user.uid;

        const payload = {
          game_name: newGoal.game,
          tipo: newGoal.type,
          valor_meta: newGoal.type === 'TEMPO' ? `${newGoal.target} horas` : 'Todas as conquistas Steam',
          data_limite: newGoal.deadline || null
        };
        const response = await api.post(`/metas/${uid}`, payload);
        
        setGoals([...goals, response.data]);
        
        setNewGoal({ game: '', type: 'CONCLUSAO', target: '', deadline: '' }); 
        toast.success('Meta criada com sucesso!');

    } catch (error) {
        console.error(error);
        toast.error('Erro ao salvar meta.');
    }
  };

  const handleDeleteGoal = async (goalId) => {
    if (!window.confirm('Tem certeza que deseja excluir esta meta?')) {
      return;
    }

    try {
      const authResponse = await api.get('/auth/me');
      const uid = authResponse.data.user.uid;

      await api.delete(`/metas/${uid}/${goalId}`);
        
      setGoals(goals.filter(goal => goal.id !== goalId));
        
      toast.success('Meta excluída com sucesso!');

    } catch (error) {
      console.error("Erro ao excluir meta", error);
      toast.error('Erro ao excluir meta.');
    }
  };
  
  return (
    <div className="container py-5">
      <div className="row">
        
        {/* Formulário de Nova Meta */}
        <div className="col-lg-4 mb-5">
          <div className="card bg-dark text-white border-0 shadow-lg rounded-4 p-4 sticky-top" style={{top: '20px'}}>
            <h4 className="fw-bold mb-4 d-flex align-items-center gap-2">
              <FaPlus className="text-danger" /> Nova Meta
            </h4>
            
            <form onSubmit={handleAddGoal}>
              
              <div className="mb-3">
                <label className="form-label text-secondary small">Selecione o Jogo</label>
                <div className="input-group">
                  <span className="input-group-text bg-dark border-secondary text-secondary"><FaGamepad /></span>
                  <select 
                    className="form-select form-control-dark text-white bg-dark border-secondary"
                    value={newGoal.game}
                    onChange={e => setNewGoal({...newGoal, game: e.target.value})}
                  >
                    <option value="">Escolha um jogo da biblioteca...</option>
                    {libraryGames.map(game => (
                      <option key={game.appid} value={game.name}>
                        {game.name}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="mb-3">
                <label className="form-label text-secondary small">Tipo de Meta</label>
                <select 
                  className="form-select form-control-dark"
                  value={newGoal.type}
                  onChange={e => setNewGoal({...newGoal, type: e.target.value})}
                >
                  <option value="CONCLUSAO">Platinar (todas as conquistas Steam)</option>
                  <option value="TEMPO">Tempo de jogo (horas)</option>
                </select>
              </div>

              <div className="mb-3">
                <label className="form-label text-secondary small">Alvo em horas</label>
                <input 
                  type="number"
                  min="1"
                  step="1"
                  className="form-control form-control-dark" 
                  placeholder="Ex: 50"
                  value={newGoal.target}
                  onChange={e => setNewGoal({...newGoal, target: e.target.value})}
                  disabled={newGoal.type !== 'TEMPO'}
                />
              </div>

              <div className="mb-4">
                <label className="form-label text-secondary small">Prazo (Data Limite)</label>
                <input 
                  type="date" 
                  className="form-control form-control-dark"
                  value={newGoal.deadline}
                  onChange={e => setNewGoal({...newGoal, deadline: e.target.value})}
                />
              </div>

              <button type="submit" className="btn btn-brand-red w-100 fw-bold">
                Criar Meta
              </button>
            </form>
          </div>
        </div>

        {/* Lista de Metas com layout corrigido */}
        <div className="col-lg-8">
          <div className="d-flex align-items-center justify-content-between mb-4">
            <h2 className="text-white fw-bold mb-0">Minhas Metas Atuais</h2>
            <span className="badge bg-secondary">{goals.length} Ativas</span>
          </div>

          <div className="row g-3">
            {goals.map((goal, index) => {
              const goalTypeLabel = goal.tipo === 'TEMPO' ? 'Tempo' : 'Platinar';
              const progress = Math.max(0, Math.min(100, Number(goal.percentual) || 0));
              return (
              <div key={goal.id || index} className="col-12">
                
                <div className="card bg-dark border border-secondary border-opacity-25 rounded-4 p-3 text-white metas-card">

                  <div className="d-flex justify-content-between align-items-center mb-3">
                    
                    <div className="d-flex align-items-center gap-3">
                      <h5 className="fw-bold mb-0 text-primary">{goal.game_name}</h5>
                      <span className={`badge ${goal.tipo === 'TEMPO' ? 'bg-info' : 'bg-success'}`}>
                        {goalTypeLabel}
                      </span>
                    </div>
                    
                    <div className="d-flex align-items-center gap-3 text-secondary">
                      <div className="d-flex align-items-center gap-1 small">
                        <FaCalendarAlt /> 
                        <span>{goal.data_limite || 'Sem prazo'}</span>
                      </div>
                      
                      <button 
                        onClick={() => handleDeleteGoal(goal.id)}
                        title="Excluir Meta"
                        style={{ 
                          background: 'none', 
                          border: 'none', 
                          color: 'var(--bs-danger)', 
                          cursor: 'pointer', 
                          padding: '0'
                        }}
                      >
                        <FaTrash size={14} />
                      </button>
                    </div>
                  </div>

                  {/* PROGRESSO */}
                  <div>
                    <div className="d-flex justify-content-between small mb-1 text-secondary progress-info">
                      <span>Progresso</span>
                      <span>Alvo: {goal.valor_meta} · {goal.progresso_atual || 'Sem progresso'} ({progress}%)</span>
                    </div>

                    <div className="progress bg-black">
                      <div 
                        className={`progress-bar ${progress === 100 ? 'bg-success' : 'bg-brand-red'}`} 
                        role="progressbar" 
                        style={{ width: `${progress}%` }}
                      ></div>
                    </div>
                  </div>

                </div>
              </div>
              );
            })}

            {!loading && goals.length === 0 && (
              <div className="text-center text-secondary py-5">
                <FaBullseye size={48} className="mb-3 opacity-50" />
                <p>Nenhuma meta definida. Crie uma para começar!</p>
              </div>
            )}

          </div>
        </div>

      </div>
    </div>
  );
};

export default Metas;
