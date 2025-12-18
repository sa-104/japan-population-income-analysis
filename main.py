import pandas as pd
import numpy as np
import sqlite3 
import matplotlib.pyplot as plt

plt.rcParams['font.family'] = 'Yu Gothic'

conn = sqlite3.connect('./data.db')

#人口年齢別
df_population_age = pd.read_csv('age_all.csv',encoding='shift_jis',skiprows=12)
df_population_age['age'] = df_population_age['Unnamed: 0']
df_population_age = df_population_age.drop([1,2,3,4,5]).reset_index()
age_population = df_population_age.melt(
    id_vars=['age'],
    value_vars= ['2014','2015','2016','2017','2018','2019','2020','2021','2022','2023','2024'],
    var_name= 'year',
    value_name= 'population'
)

age_population.to_sql('agepopulation',conn,index=False,if_exists='replace')


#高齢化率の算出
elderly_ratio = pd.read_sql_query("""
SELECT year,ROUND(SUM
                (CASE 
                    WHEN age IN ('65〜69歳','70〜74歳','75〜79歳','80〜84歳','85〜89歳','90〜94歳','95〜99歳','100歳以上') THEN population 
                    ELSE 0 
                END)* 100.0 / 
                MAX(CASE WHEN age='総数' THEN population END),2) AS elderly_ratio
FROM agepopulation
GROUP BY year
ORDER BY year

""",conn)

plt.figure(figsize=(10,6))
plt.plot(elderly_ratio['year'],elderly_ratio['elderly_ratio'],marker="o")
#plt.tight_layout()
plt.xlabel('year')
plt.ylabel('高齢化率')
plt.title('高齢化率の推移(2014~2024)')



#人口推移（2014～2024）
df_population_pref = pd.read_csv('population_pref.csv', encoding='shift_jis',skiprows=14)
df_population_pref[['pref_code','prefecture']] = df_population_pref['Unnamed: 0'].str.split(' ',expand=True)

prefecture_population = df_population_pref.melt(
    id_vars=['pref_code','prefecture'],
    value_vars= ['2014','2015','2016','2017','2018','2019','2020','2021','2022','2023','2024'],
    var_name= 'year',
    value_name= 'population'
)

prefecture_population = prefecture_population[prefecture_population['prefecture'].notna()]
prefecture_population['population'] = prefecture_population['population'].astype(int)
prefecture_population['year'] = prefecture_population['year'].astype(int)

prefecture_population.to_sql('prefecturepopulation',conn, index=False, if_exists='replace')



#人口ランキングTOP10（2011~2022）
population_rank = pd.read_sql_query("""                                
            SELECT prefecture,population,year
            FROM (
                                     SELECT prefecture,population,year,
                                     ROW_NUMBER() OVER(
                                     PARTITION BY year
                                     ORDER BY population DESC) AS rn
                                     FROM prefecturepopulation
                                     WHERE year BETWEEN 2014 AND 2022
                  ) AS ranked                   
            WHERE rn <= 10                    
            ORDER BY year ASC
            
""",conn)

plt.figure(figsize=(12,6))

prefs = population_rank['prefecture'].unique()

for pref in prefs:
    data = population_rank[population_rank['prefecture'] == pref]
    plt.plot(data['year'],data['population'], marker = 'o', label = pref)

plt.title('上位5都道府県の人口推移 (2014-2022)')
plt.xlabel('年')
plt.ylabel('人口')
plt.legend(title='都道府県', bbox_to_anchor=(1.02, 1), loc='upper left')
plt.grid(True)
plt.tight_layout()    


#所得推移（2022）
df_income_pref = pd.read_csv('income_pref.csv', encoding='utf-8',skiprows=4)
df_income_pref['prefecture'] = df_income_pref['Unnamed: 0']
prefecture_income = df_income_pref.melt(
    id_vars=['prefecture'],
    value_vars= ['2011','2012','2013','2014','2015','2016','2017','2018','2019','2020','2021','2022'],
    var_name= 'year',
    value_name= 'income'
)
prefecture_income['income'] = (
    prefecture_income['income']
    .astype(str)
    .str.replace(',', '', regex=False)
    .replace('-', np.nan)
)

prefecture_income['income'] = prefecture_income['income'].astype(float)
prefecture_income['income'] = prefecture_income['income'].fillna(0)
prefecture_income['year'] = prefecture_income['year'].astype(int)

prefecture_income.to_sql('prefectureincome',conn, index=False, if_exists='replace')

#所得ランキングTOP10（2011~2022）
income_rank = pd.read_sql_query("""                                
            SELECT prefecture,income,year
            FROM (
                                SELECT prefecture,income,year,
                                ROW_NUMBER() OVER(
                                     PARTITION BY year
                                     ORDER BY income DESC) AS rn
                                FROM prefectureincome
                                WHERE year BETWEEN 2014 AND 2022) AS ranked
            WHERE rn <= 10                    
            ORDER BY year ASC
""",conn)

plt.figure(figsize=(12,6))

prefs = income_rank['prefecture'].unique()

for pref in prefs:
    data = income_rank[income_rank['prefecture'] == pref].sort_values('year')
    plt.plot(data['year'],data['income'], marker = 'o', label = pref)

plt.title('上位10都道府県の所得推移 (2014-2022)')
plt.xlabel('年')
plt.ylabel('所得')
plt.legend(title='都道府県', bbox_to_anchor=(1.02, 1), loc='upper left')
plt.grid(True)
plt.tight_layout()    




#人口推移と所得の相関　（2014～2022）
correlation_pop_in = pd.read_sql_query("""
SELECT
    year,
    prefecture,
    population,
    income
FROM (
    SELECT
        p.year,
        p.prefecture,
        p.population,
        i.income,
        ROW_NUMBER() OVER (
            PARTITION BY p.year
            ORDER BY p.population DESC
        ) AS pop_rank
    FROM prefecturepopulation p
    JOIN prefectureincome i
        ON p.prefecture = i.prefecture
       AND p.year = i.year
    WHERE p.year BETWEEN 2014 AND 2022
)
WHERE pop_rank <= 20
ORDER BY year ASC, population DESC;


""",conn) 

plt.figure(figsize=(10,6))

years = correlation_pop_in['year'].unique()
years.sort()

for year in years:
    data = correlation_pop_in[correlation_pop_in['year'] == year]
    plt.scatter(
        data['population'],
        data['income'],
        label = str(year)
    )

plt.xlabel('population')
plt.ylabel('income')
plt.title('人口推移と所得の相関')
plt.legend(title='year', bbox_to_anchor=(1.05, 1), loc='upper left')
plt.tight_layout()
plt.show()


#相関(数値)
correlation = correlation_pop_in[['population','income']].corr()
print(correlation)
