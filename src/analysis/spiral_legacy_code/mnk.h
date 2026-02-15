/*
 * mnk.h
 *
 *  Created on: 2 марта 2017
 *      Author: vova
 */




class mnk
{
	private:
	int m;
	double ** C;
	double ** Cinv;
	double * Y;
	double * A;
	double * EA;


	void creat_sum(double * , double y);
	void creat_sum(double * , double y, int l);

	public:
	mnk(int mm)
	{
		m=mm;
		A=new double [m];
		EA=new double [m];
		Y=new double [m];
		C=new double *[m];
		Cinv=new double *[m];
		for(int i=0;i<m;++i)
			{
				C[i]=new double[m];
				Cinv[i]=new double[m];
			}
	}

	void get_null();
	void get_null_A();
	int put_data(char* FileName,double sigm);
	void inversion();
	void mulip_matrix_vector();
	int calc_errors(double *K,double *EK,int pmax, double sigm, double sig_k);
	double calc_sigm(char* FileName, double sigm, double sig_n);
	void show_res();
	void show_res(double*K,int p);
	void calc_mnk(double **data,int n,int p, double *P);
	int put_data_array(double ** array_i, int n,int p, double sigm,double sig_n, double *K);
	double calc_sigm(double ** data, int n,int p, double sigm_old,double sig_n, double *K);
	void get_fit( double *P, int pmax);

	~mnk()
	{
		delete []A;
		delete []EA;
		delete []Y;
		for(int i=0;i<m;++i)
		{
		delete []C[i];
		delete []Cinv[i];
		}
	}
};

void mnk::get_null()
{
	for(int i=0;i<m;++i)
		{
			for(int j=0;j<m;++j)
			{
				C[i][j]=0;
				Cinv[i][j]=0;
			}
			Y[i]=0;
			EA[i]=0;
		}
}

void mnk::get_null_A()
{
	for(int i=0;i<m;++i)
		A[i]=0;
}

void mnk::get_fit( double *P, int pmax)
{
	int k=0;
	for(int i=0;i<pmax;++i)
	{
		if(P[i]!=0.0)
		{
			P[i]=A[k];
			k++;
		}else{P[i]=0;}
	}
}


int mnk::put_data(char* FileName, double sigm)
{
	FILE * f=fopen(FileName,"r");
	if(!f)
	{
		printf("Invalid file data %s\n",FileName);
		return 0;
	}

	double * L=new double [m];
	double y;
	int count=0;
	double FUN=0;
	while(!feof(f))
	{
		L[0]=1.0;
		FUN=A[0];
		for(int i=1;i<m;++i)
		{
			fscanf(f,"%lf",&L[i]);
			//printf("%lf\t",L[i]);
			FUN+=A[i]*L[i];
		}

		fscanf(f,"%lf",&y);
		//printf("%lf\n",y);

		if(fabs(FUN-y)<=3.0*sigm)
		{
			creat_sum(L,y);
			count++;
		}
	}
	delete []L;
return count;
}

void mnk::creat_sum(double * L,double y, int l)
{
	for(int i=0;i<l;i++)
	{
		for(int j=0;j<l;j++)
		{
			C[i][j]+=L[i]*L[j];
		}
		Y[i]+=L[i]*y;
	}
}

void mnk::creat_sum(double * L,double y)
{
	for(int i=0;i<m;i++)
	{
		for(int j=0;j<m;j++)
		{
			C[i][j]+=L[i]*L[j];
		}
		Y[i]+=L[i]*y;
	}
}

int mnk::calc_errors(double *K,double *EK,int pmax, double sigm,double student)
{
	int k=0;
	int n=0;
	for(int i=0;i<pmax;++i)
	{
		if(K[i]!=0.0)
		{
			EA[k]=sigm*sqrt(Cinv[k][k]);
			if(fabs(A[k])<student*EA[k])
			{
				K[i]=0.0;
			}else
			{
				K[i]=A[k];
				EK[i]=EA[k];
				++n;
			}
			k++;
		}
	}
	return n;
}
double mnk::calc_sigm(char* FileName,double sigm_old, double sig_n )
{
	FILE * f=fopen(FileName,"r");
		if(!f)
		{
			printf("Invalid file data %s\n",FileName);
			return 0;
		}

		double * L=new double [m];
		double y;
		int count=0;
		double FUN=0;
		double sigm=0;
		while(!feof(f))
		{
			FUN=A[0];
			for(int i=1;i<m;++i)
			{
				fscanf(f,"%lf",&L[i]);
				FUN+=A[i]*L[i];
			}

			fscanf(f,"%lf",&y);
			//printf("%lf\n",y);

			if(fabs(FUN-y)<sig_n*sigm_old)
			{
			sigm+=(FUN-y)*(FUN-y);
			count++;
			}
		}
		delete []L;
	return sqrt(sigm/(count-m));
}
void mnk::inversion()
{
	double temp = 0;
	for(int i = 0; i < m; i++)
	{
		for(int j = 0; j < m; j++)
		{
			if(i == j)
				Cinv[i][j] = 1.0;
			else
				Cinv[i][j] = 0;
		}
	}

	for(int k = 0; k < m; k++)
	{
		temp = C[k][k];
		for(int j = 0; j < m; j++)
		{
			C[k][j] /= temp;
			Cinv[k][j] /= temp;
		}

		for(int i = k+1; i < m; i++)
		{
			temp = C[i][k];
			for(int j = 0; j < m; j++)
			{
				C[i][j] -= C[k][j]*temp;
				Cinv[i][j] -= Cinv[k][j]*temp;
			}
		}
	}
	for(int k = m-1; k > 0; k--)
	{
		for(int i = k-1; i >= 0; i--)
		{
			temp = C[i][k];
			for(int j = 0; j < m; j++)
			{
				C[i][j] -= C[k][j]*temp;
				Cinv[i][j] -= Cinv[k][j]*temp;
			}
		}
	}

}

void mnk::mulip_matrix_vector()
{
	for(int i=0;i<m;++i)
	for(int j=0;j<m;++j)
		A[i]+=Cinv[i][j]*Y[j];
}



void mnk::show_res()
{
	for(int i=0;i<m;++i)
	printf("%lf\t+-%lf\t",A[i],EA[i]);
	printf("\n");
}
void mnk::show_res(double *K,int p)
{
	for(int i=0;i<p;++i)
	{
		if(K[i]!=0.0)
		{
			printf("%lf\t+-%lf\t",A[i],EA[i]);
		}
		else{printf("%lf\t+-%lf\t",0.0,0.0);}
	}
	printf("\n");
}

int mnk::put_data_array(double ** data, int n, int p, double sigm, double sig_n, double *K)
{
	double * L=new double [m];
	double y;
	int count=0;
	double FUN=0;

	for(int i=0;i<n;++i)
	{
		int l=0;
		if(K[0]!=0.0)
		{
			FUN=K[0];
			L[0]=1.0;
			l++;
		}else{FUN=0.0;}

		for(int j=0;j<p-1;++j)
		{
			if(K[j+1]!=0.0)
			{
				L[l]=data[i][j];
				FUN+=K[j+1]*L[l];
				l++;
			}
		}

		y=data[i][p-1];

		if(fabs(FUN-y)<=sig_n*sigm)
		{
			creat_sum(L,y,l);
			count++;
		}
	}

	delete []L;
return count;
}

double mnk::calc_sigm(double ** data, int n,int p, double sigm_old, double sig_n, double *K)
{
		double * L=new double [m];
		double y;
		int count=0;
		double FUN=0;
		double sigm=0;
		int l=0;

		for(int i=0;i<n;++i)
			{
				if(K[0]!=0.0)
				{
				FUN=K[0];
				L[0]=1.0;
				l=1;
				}else
				{
					FUN=0;
					l=0;
				}
				for(int j=0;j<p-1;++j)
				{
					if(K[j+1]!=0.0)
					{
						L[l]=data[i][j];
						FUN+=K[j+1]*L[l];
						l++;
					}
				}
				y=data[i][p-1];

				//if(i%100==0)printf("FUN=%lf\ty=%lf\n",FUN,y);

			if(fabs(FUN-y)<=sig_n*sigm_old)
			{
			sigm+=(FUN-y)*(FUN-y);
			count++;
			}
		}
		delete []L;
	return sqrt(sigm/(count-l));
}
double calc_mnk(double **data,int n, double *P, double *EP,int pmax, double sig_n, double sig_k)
{

	double sigma=1000000000.0;
	double temp_sigma=1.0;

	int p=pmax;
	//double * K=new double[pmax];
	for(int i=0;i<pmax;++i)
		P[i]=1.0;

	int count;
	//printf("pmax=%d\n",pmax);
	do
	{
		mnk obj(p);
		obj.get_null();
		temp_sigma=sigma;

		count=obj.put_data_array(data,n,pmax,temp_sigma,sig_n, P);
		//fprintf(stderr,"load %d data\n",count);

		obj.inversion();

		obj.get_null_A();

		obj.mulip_matrix_vector();

		obj.get_fit(P,pmax);

		//obj.show_res();

		sigma=obj.calc_sigm(data,n,pmax,temp_sigma,sig_n,P);

		p=obj.calc_errors(P,EP,pmax,sigma,sig_k);

		//fprintf(stderr,"p=%d\n",p);
		//for(int i=0;i<pmax;++i)
			//fprintf(stderr,"K[%d]=%lf+-%lf\n",i,P[i],EP[i]);

		//obj.show_res(K,pmax);

		fprintf(stderr,"dispersion=%lf\tcount=%d\n",sigma,count);
	}while(sigma<temp_sigma);

	//calculation without excluding data - one iteration

	if(count<pmax)
	{
		 p=pmax;
		//double * K=new double[pmax];
		for(int i=0;i<pmax;++i)
		P[i]=1.0;

		mnk obj(p);
		obj.get_null();

		sigma=1000000000.0;

		count=obj.put_data_array(data,n,pmax,sigma,sig_n, P);
		//fprintf(stderr,"load %d data\n",count);

		obj.inversion();

		obj.get_null_A();

		obj.mulip_matrix_vector();

		obj.get_fit(P,pmax);

		//obj.show_res();

		sigma=obj.calc_sigm(data,n,pmax,sigma,sig_n,P);

		p=obj.calc_errors(P,EP,pmax,sigma,sig_k);

		//fprintf(stderr,"p=%d\n",p);
		//for(int i=0;i<pmax;++i)
			//fprintf(stderr,"K[%d]=%lf+-%lf\n",i,P[i],EP[i]);

		//obj.show_res(K,pmax);

		fprintf(stderr,"dispersion=%lf\tcount=%d\n",sigma,count);
	}

	for(int i=0;i<pmax;++i)
				fprintf(stderr,"K[%d]=%lf+-%lf\n",i,P[i],EP[i]);

return sigma;
}

