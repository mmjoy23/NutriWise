import { useState } from 'react';
import { AppLayout, type WorkspaceSection } from './components/AppLayout.tsx';
import { AlgorithmComparisonPage } from './pages/AlgorithmComparisonPage.tsx';
import { DashboardPage } from './pages/DashboardPage.tsx';
import { FoodBasketPage } from './pages/FoodBasketPage.tsx';
import { HomePage } from './pages/HomePage.tsx';
import { LoginPage } from './pages/LoginPage.tsx';
import { OptimizationResultsPage } from './pages/OptimizationResultsPage.tsx';
import { RegisterPage } from './pages/RegisterPage.tsx';

type View = 'home' | 'login' | 'register' | 'workspace';

const SECTION_TITLES: Record<WorkspaceSection, string> = {
  dashboard: 'Dashboard',
  basket: 'Food Basket',
  results: 'Optimization Results',
  comparison: 'Algorithm Comparison',
};

export default function App() {
  const [view, setView] = useState<View>('home');
  const [section, setSection] = useState<WorkspaceSection>('dashboard');

  if (view === 'login') {
    return (
      <LoginPage
        onNavigateRegister={() => setView('register')}
        onBackHome={() => setView('home')}
      />
    );
  }

  if (view === 'register') {
    return (
      <RegisterPage
        onNavigateLogin={() => setView('login')}
        onBackHome={() => setView('home')}
      />
    );
  }

  if (view === 'workspace') {
    return (
      <AppLayout
        activeSection={section}
        pageTitle={SECTION_TITLES[section]}
        onSelectSection={setSection}
        onLogout={() => {
          setSection('dashboard');
          setView('home');
        }}
      >
        {section === 'dashboard' && <DashboardPage />}
        {section === 'basket' && <FoodBasketPage />}
        {section === 'results' && <OptimizationResultsPage />}
        {section === 'comparison' && <AlgorithmComparisonPage />}
      </AppLayout>
    );
  }

  return (
    <HomePage
      onNavigateLogin={() => setView('login')}
      onNavigateRegister={() => setView('register')}
      onEnterWorkspace={() => {
        setSection('dashboard');
        setView('workspace');
      }}
    />
  );
}
